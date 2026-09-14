import asyncio, json, math, re
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, urlparse
import fitz
import httpx
from fastapi import HTTPException
from app.core.config import get_settings

settings = get_settings()


def local_document_path(storage_path: str) -> Path:
    """Resolve a generated relative object key without allowing a user path escape."""
    relative = PurePosixPath(storage_path)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() != ".pdf":
        raise HTTPException(400, "Invalid document storage path.")
    root = Path(settings.local_document_dir).expanduser().resolve()
    target = (root / Path(*relative.parts)).resolve()
    if root != target.parent and root not in target.parents:
        raise HTTPException(400, "Invalid document storage path.")
    return target


async def store_pdf(storage_path: str, data: bytes, mime_type: str = "application/pdf") -> None:
    """Persist original uploads locally by user while document metadata/chunks remain in SQL."""
    if settings.document_storage_mode.lower() == "local":
        target = local_document_path(storage_path)
        try:
            await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
            await asyncio.to_thread(target.write_bytes, data)
        except OSError as exc:
            raise HTTPException(507, "Unable to save the document to local storage.") from exc
        return
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise HTTPException(503, "Supabase Storage is not configured. Set storage mode to local or configure Supabase.")
    def upload():
        from supabase import create_client
        create_client(settings.supabase_url, settings.supabase_service_role_key).storage.from_(settings.supabase_storage_bucket).upload(storage_path, data, {"content-type": mime_type, "upsert": "false"})
    try:
        await asyncio.to_thread(upload)
    except Exception as exc:
        raise HTTPException(502, "Unable to store the document securely.") from exc


async def delete_pdf(storage_path: str) -> None:
    if settings.document_storage_mode.lower() == "local":
        target = local_document_path(storage_path)
        if target.exists():
            await asyncio.to_thread(target.unlink)
        return
    if not settings.supabase_url or not settings.supabase_service_role_key: return
    def delete():
        from supabase import create_client
        create_client(settings.supabase_url, settings.supabase_service_role_key).storage.from_(settings.supabase_storage_bucket).remove([storage_path])
    await asyncio.to_thread(delete)


def chunks_from_pdf(data: bytes, words=900, overlap=140):
    pages = []
    with fitz.open(stream=data, filetype="pdf") as pdf:
        for number, page in enumerate(pdf, 1):
            text = page.get_text("text").strip()
            if text: pages.append((number, text))
    chunks = []
    for page, text in pages:
        tokens = text.split()
        start = 0
        while start < len(tokens):
            part = " ".join(tokens[start:start + words])
            if part: chunks.append({"content": part, "page_number": page})
            start += max(1, words - overlap)
    return chunks


class AIService:
    def _client(self):
        if not settings.openai_api_key: raise HTTPException(503, "OPENAI_API_KEY is not configured.")
        from openai import AsyncOpenAI
        return AsyncOpenAI(api_key=settings.openai_api_key)

    async def text(self, prompt: str, temperature=0.3) -> str:
        response = await self._client().responses.create(model=settings.openai_model, input=prompt, temperature=temperature)
        return response.output_text or ""

    async def structured(self, prompt: str, schema: dict) -> dict:
        enriched = prompt + "\nReturn only valid JSON matching this schema:\n" + json.dumps(schema)
        for attempt in range(2):
            try:
                raw = await self.text(enriched, 0.1)
                raw = re.sub(r"^```json\s*|\s*```$", "", raw.strip())
                return json.loads(raw)
            except (json.JSONDecodeError, ValueError) as exc:
                if attempt: raise HTTPException(502, "AI returned an invalid structured response.") from exc
                enriched += "\nThe previous response was invalid JSON. Correct it."

    async def embeddings(self, texts: list[str]) -> list[list[float]]:
        """Embed bounded batches so a large textbook never becomes one API request."""
        if not texts:
            return []
        results: list[list[float]] = []
        for offset in range(0, len(texts), 64):
            batch = texts[offset:offset + 64]
            response = await self._client().embeddings.create(model=settings.openai_embedding_model, input=batch)
            results.extend(item.embedding for item in response.data)
        if len(results) != len(texts):
            raise HTTPException(502, "Embedding provider returned an incomplete result.")
        return results


def cosine(a, b):
    if not a or not b: return 0.0
    dot = sum(x*y for x, y in zip(a,b)); na = sum(x*x for x in a) ** .5; nb = sum(y*y for y in b) ** .5
    return dot / (na * nb) if na and nb else 0.0


def safe_url(value: str) -> bool:
    return urlparse(value).scheme in {"http", "https"}


async def discover_resources(query: str):
    async def youtube():
        if not settings.youtube_api_key: return []
        async with httpx.AsyncClient(timeout=12) as client:
            r = await client.get("https://www.googleapis.com/youtube/v3/search", params={"part":"snippet", "q":query, "type":"video", "maxResults":3, "videoDuration":"medium", "key":settings.youtube_api_key}); r.raise_for_status()
            return [{"type":"video","title":i["snippet"]["title"],"url":f"https://www.youtube.com/watch?v={i['id']['videoId']}","source":"YouTube","description":i["snippet"]["description"],"thumbnail_url":i["snippet"]["thumbnails"].get("medium",{}).get("url"),"author":i["snippet"]["channelTitle"],"quality_score":70} for i in r.json().get("items", [])]
    async def web():
        if not settings.tavily_api_key: return []
        async with httpx.AsyncClient(timeout=12) as client:
            r = await client.post("https://api.tavily.com/search", json={"api_key":settings.tavily_api_key,"query":query,"max_results":3,"search_depth":"basic"}); r.raise_for_status()
            return [{"type":"article","title":i.get("title", "Resource"),"url":i["url"],"source":urlparse(i["url"]).netloc,"description":i.get("content", ""),"quality_score":float(i.get("score", 0))*100} for i in r.json().get("results", []) if safe_url(i["url"])]
    values = await asyncio.gather(youtube(), web(), return_exceptions=True)
    all_items = [x for group in values if isinstance(group, list) for x in group]
    seen = set(); output = []
    for item in sorted(all_items, key=lambda x:x["quality_score"], reverse=True):
        norm = item["url"].rstrip("/").lower()
        if norm not in seen: output.append(item); seen.add(norm)
        if len(output) == 3: break
    return output


def youtube_reference(url: str) -> tuple[str, str]:
    """Return a validated YouTube resource kind and id from a user supplied URL."""
    parsed = urlparse(url.strip())
    host = parsed.netloc.lower().removeprefix("www.")
    if host not in {"youtube.com", "m.youtube.com", "youtu.be"}:
        raise HTTPException(422, "Provide a public YouTube video or playlist URL.")
    query = parse_qs(parsed.query)
    playlist_id = query.get("list", [None])[0]
    if playlist_id:
        return "playlist", playlist_id
    if host == "youtu.be":
        video_id = parsed.path.strip("/").split("/")[0]
    elif parsed.path == "/watch":
        video_id = query.get("v", [None])[0]
    elif parsed.path.startswith("/shorts/") or parsed.path.startswith("/embed/"):
        video_id = parsed.path.strip("/").split("/")[-1]
    else:
        video_id = None
    if not video_id:
        raise HTTPException(422, "The YouTube URL does not contain a video or playlist id.")
    return "video", video_id


async def youtube_course_videos(url: str) -> tuple[str, list[dict]]:
    """Fetch genuine playlist/video metadata using the official YouTube Data API."""
    if not settings.youtube_api_key:
        raise HTTPException(503, "YOUTUBE_API_KEY is not configured.")
    kind, resource_id = youtube_reference(url)
    async with httpx.AsyncClient(timeout=15) as client:
        if kind == "playlist":
            response = await client.get("https://www.googleapis.com/youtube/v3/playlistItems", params={"part": "snippet,contentDetails", "playlistId": resource_id, "maxResults": 50, "key": settings.youtube_api_key})
            response.raise_for_status()
            items = response.json().get("items", [])
            videos = [{
                "video_id": item.get("contentDetails", {}).get("videoId"),
                "title": item.get("snippet", {}).get("title", "YouTube lesson"),
                "description": item.get("snippet", {}).get("description", ""),
                "thumbnail_url": item.get("snippet", {}).get("thumbnails", {}).get("medium", {}).get("url"),
                "author": item.get("snippet", {}).get("videoOwnerChannelTitle") or item.get("snippet", {}).get("channelTitle"),
            } for item in items]
        else:
            response = await client.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "snippet", "id": resource_id, "key": settings.youtube_api_key})
            response.raise_for_status()
            items = response.json().get("items", [])
            videos = [{
                "video_id": item["id"],
                "title": item.get("snippet", {}).get("title", "YouTube lesson"),
                "description": item.get("snippet", {}).get("description", ""),
                "thumbnail_url": item.get("snippet", {}).get("thumbnails", {}).get("medium", {}).get("url"),
                "author": item.get("snippet", {}).get("channelTitle"),
            } for item in items]
    videos = [video for video in videos if video.get("video_id")]
    if not videos:
        raise HTTPException(404, "No public videos were found at that YouTube URL.")
    return kind, videos


def _topic_words(value: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", value.lower()) if len(word) > 2}


def rank_youtube_candidates(topic: str, candidates: list[dict]) -> list[dict]:
    """Deterministically rank official YouTube results without inventing ratings."""
    topic_words = _topic_words(topic)
    for candidate in candidates:
        searchable = _topic_words(f"{candidate['title']} {candidate['description']}")
        relevance = len(topic_words & searchable) / max(1, len(topic_words))
        views = int(candidate.get("view_count") or 0)
        likes = int(candidate.get("like_count") or 0)
        popularity = min(1.0, math.log10(views + 1) / 8)
        engagement = min(1.0, (likes / views) * 100) if views else 0.0
        candidate["quality_score"] = round((relevance * 60 + popularity * 30 + engagement * 10) * 100, 2)
    return sorted(candidates, key=lambda candidate: candidate["quality_score"], reverse=True)


async def youtube_topic_resources(topic: str, level: str) -> list[dict]:
    """Get up to three ranked, public YouTube videos for one roadmap topic."""
    if not settings.youtube_api_key:
        raise HTTPException(503, "YOUTUBE_API_KEY is not configured.")
    async with httpx.AsyncClient(timeout=15) as client:
        query = f"{topic} {level} tutorial"
        search = await client.get("https://www.googleapis.com/youtube/v3/search", params={
            "part": "snippet", "q": query, "type": "video", "maxResults": 12,
            "videoDuration": "medium", "order": "relevance", "key": settings.youtube_api_key,
        })
        search.raise_for_status()
        search_items = [item for item in search.json().get("items", []) if item.get("id", {}).get("videoId")]
        ids = ",".join(item["id"]["videoId"] for item in search_items)
        if not ids:
            return []
        details = await client.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "snippet,statistics,contentDetails", "id": ids, "key": settings.youtube_api_key})
        details.raise_for_status()
    candidates = []
    for item in details.json().get("items", []):
        duration = item.get("contentDetails", {}).get("duration", "")
        # Shorts are normally excluded by videoDuration, but discard any remaining short-form result.
        if re.fullmatch(r"PT(?:[0-1]M)?(?:[0-5]?\dS)?", duration):
            continue
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        candidates.append({
            "type": "video", "title": snippet.get("title", "YouTube lesson"),
            "url": f"https://www.youtube.com/watch?v={item['id']}", "source": "YouTube",
            "description": snippet.get("description", ""), "thumbnail_url": snippet.get("thumbnails", {}).get("medium", {}).get("url"),
            "author": snippet.get("channelTitle"), "view_count": stats.get("viewCount", 0), "like_count": stats.get("likeCount", 0),
        })
    return rank_youtube_candidates(topic, candidates)[:3]


def next_review(progress, rating):
    now = datetime.now(timezone.utc); intervals = {"again": 0, "hard": 1, "good": max(2, round(progress.stability * 2)), "easy": max(4, round(progress.stability * 3))}
    days = intervals[rating]; progress.review_count += 1; progress.success_count += rating in {"good", "easy"}; progress.stability = max(1, progress.stability * ({"again":.6,"hard":1,"good":1.8,"easy":2.5}[rating])); progress.last_reviewed_at = now; progress.next_review_at = now + timedelta(days=days)
    return progress
