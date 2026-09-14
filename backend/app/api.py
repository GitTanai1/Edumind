import asyncio
import jwt
import httpx
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.config import get_settings
from app.db import get_db
from app.models import *
from app.services import AIService, chunks_from_pdf, cosine, discover_resources, next_review, settings, store_pdf, delete_pdf, youtube_course_videos, youtube_topic_resources

router = APIRouter(prefix="/api"); security = HTTPBearer(auto_error=False)

def current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    if not credentials: raise HTTPException(401, "Authentication required.")
    try:
        issuer = settings.clerk_issuer
        # Local Clerk instances can work before CLERK_ISSUER is copied into .env.
        # Production always requires a configured, pinned issuer.
        if not issuer and settings.environment.lower() == "development":
            unverified = jwt.decode(credentials.credentials, options={"verify_signature": False, "verify_aud": False})
            candidate = str(unverified.get("iss", "")).rstrip("/")
            host = urlparse(candidate).hostname or ""
            if urlparse(candidate).scheme != "https" or not host.endswith((".clerk.accounts.dev", ".clerk.dev")):
                raise HTTPException(503, "Set CLERK_ISSUER to your Clerk instance URL.")
            issuer = candidate
        if not issuer:
            raise HTTPException(503, "Set CLERK_ISSUER to your Clerk instance URL before deploying.")
        jwks_url = settings.clerk_jwks_url or issuer.rstrip("/")+"/.well-known/jwks.json"
        key = settings.clerk_jwt_key or jwt.PyJWKClient(jwks_url).get_signing_key_from_jwt(credentials.credentials).key
        claims = jwt.decode(credentials.credentials, key, algorithms=["RS256"], issuer=issuer, options={"verify_aud": False})
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(401, "Invalid or expired Clerk token.") from exc
    clerk_id = claims.get("sub")
    if not clerk_id:
        raise HTTPException(401, "Clerk token does not identify a user.")
    user = db.query(User).filter_by(clerk_user_id=clerk_id).first()
    if not user:
        user = User(clerk_user_id=clerk_id, email=claims.get("email"), display_name=claims.get("name") or claims.get("username")); db.add(user); db.flush()
    today_start = datetime.combine(datetime.now(timezone.utc).date(), datetime.min.time(), tzinfo=timezone.utc)
    has_logged_in_today = db.query(LearningActivity.id).filter(LearningActivity.user_id == user.id, LearningActivity.activity_type == "LOGIN", LearningActivity.created_at >= today_start).first()
    if not has_logged_in_today:
        record_activity(db, user.id, "LOGIN", "Signed in to EduMind")
    db.commit(); db.refresh(user)
    return user

def owned(db, model, ident, user):
    item = db.query(model).filter(model.id == ident, model.user_id == user.id).first()
    if not item: raise HTTPException(404, "Resource not found.")
    return item


def record_activity(db: Session, user_id: str, activity_type: str, title: str, context_type: str | None = None, context_id: str | None = None, metadata: dict | None = None):
    db.add(LearningActivity(user_id=user_id, activity_type=activity_type, title=title, context_type=context_type, context_id=context_id, metadata_json=metadata or {}))


def serialize_preferences(preferences: UserPreference):
    return {"daily_goal_minutes": preferences.daily_goal_minutes, "reminders_enabled": preferences.reminders_enabled, "preferred_difficulty": preferences.preferred_difficulty, "preferred_resource_type": preferences.preferred_resource_type}

@router.get("/health")
def health(): return {"status":"ok"}
@router.get("/users/me")
def me(user=Depends(current_user)): return {"id":user.id,"email":user.email,"display_name":user.display_name}


@router.get("/users/me/preferences")
def get_preferences(db: Session = Depends(get_db), user=Depends(current_user)):
    preferences = db.get(UserPreference, user.id)
    if not preferences:
        preferences = UserPreference(user_id=user.id); db.add(preferences); db.commit(); db.refresh(preferences)
    return serialize_preferences(preferences)


@router.put("/users/me/preferences")
def update_preferences(payload: dict, db: Session = Depends(get_db), user=Depends(current_user)):
    preferences = db.get(UserPreference, user.id)
    if not preferences:
        preferences = UserPreference(user_id=user.id)
        db.add(preferences)
    if "daily_goal_minutes" in payload:
        value = int(payload["daily_goal_minutes"])
        if value not in {15, 30, 45, 60, 90, 120}: raise HTTPException(422, "daily_goal_minutes must be a supported duration.")
        preferences.daily_goal_minutes = value
    if "reminders_enabled" in payload: preferences.reminders_enabled = bool(payload["reminders_enabled"])
    if "preferred_difficulty" in payload: preferences.preferred_difficulty = str(payload["preferred_difficulty"])[:40]
    if "preferred_resource_type" in payload: preferences.preferred_resource_type = str(payload["preferred_resource_type"])[:40]
    db.commit(); db.refresh(preferences); return serialize_preferences(preferences)


@router.get("/users/me/activity")
def recent_activity(limit: int = 10, db: Session = Depends(get_db), user=Depends(current_user)):
    safe_limit = min(max(limit, 1), 30)
    items = db.query(LearningActivity).filter_by(user_id=user.id).order_by(LearningActivity.created_at.desc()).limit(safe_limit).all()
    return [{"id": item.id, "type": item.activity_type, "title": item.title, "context_type": item.context_type, "context_id": item.context_id, "created_at": item.created_at, "metadata": item.metadata_json} for item in items]


def consecutive_activity_days(activities: list[LearningActivity], activity_type: str) -> int:
    days = {activity.created_at.date() for activity in activities if activity.activity_type == activity_type and activity.created_at}
    cursor = datetime.now(timezone.utc).date()
    if cursor not in days:
        cursor -= timedelta(days=1)
    total = 0
    while cursor in days:
        total += 1
        cursor -= timedelta(days=1)
    return total


@router.get("/users/me/dashboard")
def personal_dashboard(db: Session = Depends(get_db), user=Depends(current_user)):
    activities = db.query(LearningActivity).filter_by(user_id=user.id).order_by(LearningActivity.created_at.desc()).all()
    courses = db.query(Course).filter_by(user_id=user.id).order_by(Course.created_at.desc()).all()
    roadmaps = db.query(Roadmap).filter_by(user_id=user.id).order_by(Roadmap.created_at.desc()).all()
    studied_minutes = sum(min(240, max(0, int(activity.metadata_json.get("minutes", 0)))) for activity in activities if activity.activity_type == "LESSON_STUDIED")
    flashcards_reviewed = sum(1 for activity in activities if activity.activity_type == "FLASHCARD_REVIEWED")
    quotes = ["A small focused session today makes tomorrow easier.", "Progress is built from the next useful lesson, not perfect plans.", "Keep the promise you made to your future self—one study block at a time.", "Consistency turns difficult subjects into familiar territory."]
    quote = quotes[(datetime.now(timezone.utc).timetuple().tm_yday + len(user.id)) % len(quotes)]
    return {"display_name": user.display_name or "Learner", "quote": quote, "login_streak_days": consecutive_activity_days(activities, "LOGIN"), "study_streak_days": consecutive_activity_days(activities, "LESSON_STUDIED"), "hours_studied": round(studied_minutes / 60, 1), "flashcards_reviewed_total": flashcards_reviewed, "lessons_completed_total": sum(1 for activity in activities if activity.activity_type == "LESSON_COMPLETED"), "courses": [serialize_course(course) for course in courses[:12]], "roadmaps": [serialize_roadmap(roadmap) for roadmap in roadmaps[:12]]}

@router.post("/documents")
async def upload(file: UploadFile=File(...), subject: str|None=Form(None), db:Session=Depends(get_db), user=Depends(current_user)):
    # Some OS file pickers use application/octet-stream for valid PDFs. The signature
    # validation below is the security boundary, alongside the required .pdf extension.
    accepted_types = {"application/pdf", "application/x-pdf", "application/octet-stream", None}
    if file.content_type not in accepted_types or not (file.filename or "").lower().endswith(".pdf"): raise HTTPException(400,"Only PDF files are accepted.")
    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "The uploaded file is not a valid PDF.")
    if len(data) > settings.max_upload_bytes: raise HTTPException(413,"PDF exceeds the 20 MB limit.")
    storage_path=f"{user.id}/{uid()}.pdf"
    try:
        chunks=chunks_from_pdf(data)
        if not chunks:
            raise HTTPException(422,"No selectable text found. OCR is not enabled on this deployment.")
        embeddings=await AIService().embeddings([x["content"] for x in chunks])
        await store_pdf(storage_path, data)
        doc=Document(user_id=user.id,filename=file.filename or "document.pdf",storage_path=storage_path,size_bytes=len(data),subject=subject,status="PROCESSING")
        db.add(doc); db.flush()
        db.add_all([DocumentChunk(document_id=doc.id,user_id=user.id,chunk_index=i,content=x["content"],page_number=x["page_number"],embedding=embeddings[i]) for i,x in enumerate(chunks)])
        doc.total_chunks=len(chunks); doc.status="READY"
        record_activity(db, user.id, "DOCUMENT_UPLOADED", f"Uploaded {doc.filename}", "document", doc.id, {"chunks": len(chunks)})
        db.commit(); db.refresh(doc)
        return serialize_doc(doc)
    except Exception:
        db.rollback()
        try:
            await delete_pdf(storage_path)
        except (HTTPException, httpx.HTTPError):
            pass
        raise

def serialize_doc(d): return {"id":d.id,"filename":d.filename,"subject":d.subject,"status":d.status,"total_chunks":d.total_chunks,"created_at":d.created_at}
@router.get("/documents")
def documents(db:Session=Depends(get_db), user=Depends(current_user)): return [serialize_doc(d) for d in db.query(Document).filter_by(user_id=user.id).order_by(Document.created_at.desc()).all()]
@router.delete("/documents/{document_id}")
async def delete_document(document_id:str,db:Session=Depends(get_db),user=Depends(current_user)):
    doc=owned(db,Document,document_id,user); await delete_pdf(doc.storage_path); db.delete(doc); db.commit(); return {"deleted":True}
@router.post("/documents/{document_id}/ask")
async def ask_document(document_id:str,payload:dict,db:Session=Depends(get_db),user=Depends(current_user)):
    doc=owned(db,Document,document_id,user); question=payload.get("question","").strip()
    if not question: raise HTTPException(422,"Question is required.")
    q = (await AIService().embeddings([question]))[0]
    chunks = db.query(DocumentChunk).filter_by(document_id=doc.id, user_id=user.id)
    if db.bind.dialect.name == "postgresql":
        ranked = chunks.order_by(DocumentChunk.embedding.cosine_distance(q)).limit(5).all()
    else:
        ranked = sorted(chunks.all(), key=lambda c: cosine(q, c.embedding), reverse=True)[:5]
    context="\n\n".join(f"[Page {c.page_number}] {c.content}" for c in ranked)
    answer=await AIService().text(f"Answer only from the supplied study material. If absent, say so.\nMATERIAL:\n{context}\n\nQUESTION: {question}")
    return {"answer":answer,"sources":[{"document_id":doc.id,"filename":doc.filename,"page":c.page_number,"snippet":c.content[:220]} for c in ranked]}


def document_context(db: Session, document_id: str, user_id: str, limit: int = 12) -> str:
    chunks = db.query(DocumentChunk).filter_by(document_id=document_id, user_id=user_id).order_by(DocumentChunk.chunk_index).limit(limit).all()
    if not chunks:
        raise HTTPException(422, "This document has no indexed content.")
    return "\n\n".join(f"[Page {chunk.page_number}] {chunk.content}" for chunk in chunks)


@router.post("/documents/{document_id}/quiz")
async def document_quiz(document_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    doc = owned(db, Document, document_id, user)
    existing = db.query(Quiz).filter_by(user_id=user.id, document_id=doc.id).first()
    if existing:
        return quiz_public(existing)
    context = document_context(db, doc.id, user.id)
    data = await AIService().structured(f"Create five multiple-choice questions from this study material only. Include exactly four options, a zero-indexed correct_answer, concept, difficulty, and concise explanation.\nMATERIAL:\n{context}", QUIZ_SCHEMA)
    questions = data.get("questions", [])
    valid = [item for item in questions if isinstance(item, dict) and len(item.get("options", [])) == 4 and str(item.get("question", "")).strip() and 0 <= int(item.get("correct_answer", -1)) < 4]
    if not valid:
        raise HTTPException(502, "AI did not produce valid quiz questions. Please try again.")
    quiz = Quiz(user_id=user.id, document_id=doc.id, title=f"{doc.filename} quiz"); db.add(quiz); db.flush()
    for item in valid:
        db.add(QuizQuestion(quiz_id=quiz.id, question=str(item["question"])[:4000], options=item["options"], correct_answer=int(item["correct_answer"]), concept=str(item.get("concept") or doc.subject or doc.filename)[:255], difficulty=max(1, min(3, int(item.get("difficulty", 2)))), explanation=str(item.get("explanation") or "Review the supplied material.")))
    db.commit(); return quiz_public(quiz)


@router.post("/documents/{document_id}/flashcards")
async def document_flashcards(document_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    doc = owned(db, Document, document_id, user)
    cards = db.query(Flashcard).filter_by(user_id=user.id, document_id=doc.id).all()
    if cards:
        return [{"id": card.id, "front": card.front, "back": card.back, "concept": card.concept} for card in cards]
    context = document_context(db, doc.id, user.id)
    data = await AIService().structured(f"Create six concise flashcards from this study material only. Each card needs front, back, and concept.\nMATERIAL:\n{context}", {"cards":[{"front":"question","back":"answer","concept":"string"}]})
    valid = [item for item in data.get("cards", []) if isinstance(item, dict) and str(item.get("front", "")).strip() and str(item.get("back", "")).strip()]
    if not valid:
        raise HTTPException(502, "AI did not produce valid flashcards. Please try again.")
    for item in valid[:12]:
        card = Flashcard(user_id=user.id, document_id=doc.id, front=str(item["front"])[:4000], back=str(item["back"])[:6000], concept=str(item.get("concept") or doc.subject or doc.filename)[:255]); db.add(card); db.flush(); db.add(FlashcardProgress(flashcard_id=card.id, user_id=user.id))
    db.commit(); cards = db.query(Flashcard).filter_by(user_id=user.id, document_id=doc.id).all()
    return [{"id": card.id, "front": card.front, "back": card.back, "concept": card.concept} for card in cards]


SYLLABUS_SCHEMA={"title":"string","topics":["string"]}
@router.post("/documents/{document_id}/syllabus")
async def extract_syllabus(document_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    doc = owned(db, Document, document_id, user)
    context = document_context(db, doc.id, user.id, limit=20)
    data = await AIService().structured(f"Extract an editable ordered syllabus from this document. Return 3 to 30 concrete study topics only; do not invent topics not supported by the material.\nMATERIAL:\n{context}", SYLLABUS_SCHEMA)
    topics = []
    seen = set()
    for item in data.get("topics", []):
        topic = str(item).strip()[:255]
        key = topic.casefold()
        if topic and key not in seen:
            seen.add(key); topics.append(topic)
    if not topics:
        raise HTTPException(502, "No syllabus topics could be extracted from this document.")
    return {"document_id": doc.id, "title": str(data.get("title") or doc.filename)[:255], "topics": topics}


DOCUMENT_COURSE_SCHEMA = {"title":"string", "description":"string", "estimated_hours":10, "modules":[{"title":"string", "description":"string", "estimated_minutes":90, "lessons":[{"title":"string", "summary":"string", "learning_objectives":["string"], "estimated_minutes":30}]}]}
@router.post("/documents/{document_id}/generate-course")
async def generate_document_course(document_id: str, payload: dict | None = None, db: Session = Depends(get_db), user=Depends(current_user)):
    """Create only the curriculum now; document articles and YouTube resources are hydrated per opened lesson."""
    doc = owned(db, Document, document_id, user)
    existing = db.query(Course).join(CourseDocument).filter(Course.user_id == user.id, CourseDocument.document_id == doc.id, Course.source_type == "DOCUMENT").first()
    if existing:
        return serialize_course(existing)
    level = str((payload or {}).get("level", "beginner"))[:40]
    context = document_context(db, doc.id, user.id, limit=20)
    data = await AIService().structured(f"Create a concise, clearly separated learning course from this document. Build 3-8 modules and 1-6 lessons per module. Only name topics supported by the supplied material. Do not generate detailed lesson prose or URLs.\nDOCUMENT: {doc.filename}\nMATERIAL:\n{context}", DOCUMENT_COURSE_SCHEMA)
    modules = [module for module in data.get("modules", []) if isinstance(module, dict) and str(module.get("title", "")).strip() and isinstance(module.get("lessons"), list) and module["lessons"]]
    if not modules:
        raise HTTPException(502, "AI did not produce a valid course structure. Please try again.")
    course = Course(user_id=user.id, title=str(data.get("title") or doc.filename.rsplit(".", 1)[0])[:255], description=str(data.get("description") or f"A document-grounded course built from {doc.filename}.")[:8000], objective=f"Study {doc.filename}", level=level, estimated_hours=max(1.0, float(data.get("estimated_hours", 0) or 0)), source_type="DOCUMENT")
    db.add(course); db.flush(); db.add(CourseDocument(course_id=course.id, document_id=doc.id))
    for module_position, module_data in enumerate(modules[:8]):
        module = CourseModule(course_id=course.id, title=str(module_data["title"])[:255], description=str(module_data.get("description") or "")[:8000], position=module_position, estimated_minutes=max(15, int(module_data.get("estimated_minutes", 90) or 90)))
        db.add(module); db.flush()
        for lesson_position, lesson_data in enumerate(module_data["lessons"][:6]):
            if not isinstance(lesson_data, dict) or not str(lesson_data.get("title", "")).strip():
                continue
            objectives = [str(value)[:255] for value in lesson_data.get("learning_objectives", []) if str(value).strip()][:6]
            db.add(Lesson(module_id=module.id, title=str(lesson_data["title"])[:255], summary=str(lesson_data.get("summary") or "Open this topic to retrieve document-grounded study material.")[:4000], learning_objectives=objectives, position=lesson_position, estimated_minutes=max(10, int(lesson_data.get("estimated_minutes", 30) or 30))))
    record_activity(db, user.id, "DOCUMENT_COURSE_CREATED", f"Created a course from {doc.filename}", "course", course.id, {"document_id": doc.id})
    db.commit(); db.refresh(course)
    return serialize_course(course)

ROADMAP_SCHEMA={"title":"string","description":"string","estimated_hours":20,"modules":[{"title":"string","description":"string","estimated_minutes":120,"difficulty":1,"prerequisites":[],"learning_objectives":[],"topics":[]}]}
@router.post("/roadmaps")
async def create_roadmap(payload:dict,db:Session=Depends(get_db),user=Depends(current_user)):
    objective=payload.get("objective","").strip(); level=payload.get("level","beginner"); goal=payload.get("goal","general mastery")
    if not objective: raise HTTPException(422,"A learning objective is required.")
    data=await AIService().structured(f"Design a concise pedagogically ordered roadmap for: {objective}. Learner level: {level}; goal: {goal}. Use 4-8 modules.",ROADMAP_SCHEMA)
    if not isinstance(data.get("modules"),list) or not data["modules"]: raise HTTPException(502,"AI roadmap has no modules.")
    roadmap=Roadmap(user_id=user.id,title=data.get("title",objective),objective=objective,goal=goal,level=level,estimated_hours=float(data.get("estimated_hours",0))); db.add(roadmap); db.flush()
    for i,m in enumerate(data["modules"]): db.add(RoadmapModule(roadmap_id=roadmap.id,title=m.get("title",f"Module {i+1}"),description=m.get("description",""),position=i,difficulty=int(m.get("difficulty",1)),estimated_minutes=int(m.get("estimated_minutes",60)),prerequisites=m.get("prerequisites",[]),learning_objectives=m.get("learning_objectives",[]),topics=m.get("topics",[])))
    record_activity(db, user.id, "ROADMAP_CREATED", f"Created roadmap: {roadmap.title}", "roadmap", roadmap.id); db.commit(); db.refresh(roadmap); return serialize_roadmap(roadmap)
def serialize_roadmap(r): return {"id":r.id,"title":r.title,"objective":r.objective,"goal":r.goal,"level":r.level,"estimated_hours":r.estimated_hours,"modules":[{"id":m.id,"title":m.title,"description":m.description,"position":m.position,"difficulty":m.difficulty,"estimated_minutes":m.estimated_minutes,"status":m.status,"prerequisites":m.prerequisites,"learning_objectives":m.learning_objectives,"topics":m.topics} for m in r.modules]}
@router.get("/roadmaps")
def roadmaps(db:Session=Depends(get_db),user=Depends(current_user)): return [serialize_roadmap(x) for x in db.query(Roadmap).filter_by(user_id=user.id).order_by(Roadmap.created_at.desc()).all()]
@router.get("/roadmaps/{roadmap_id}")
def roadmap(roadmap_id:str,db:Session=Depends(get_db),user=Depends(current_user)): return serialize_roadmap(owned(db,Roadmap,roadmap_id,user))

@router.post("/roadmaps/{roadmap_id}/generate-course")
async def generate_course(roadmap_id:str,db:Session=Depends(get_db),user=Depends(current_user)):
    r=owned(db,Roadmap,roadmap_id,user)
    existing = db.query(Course).filter_by(user_id=user.id, roadmap_id=r.id, source_type="ROADMAP").first()
    if existing:
        return serialize_course(existing)
    course=Course(user_id=user.id,roadmap_id=r.id,title=r.title,description=f"A guided course for {r.objective}",objective=r.objective,level=r.level,estimated_hours=r.estimated_hours,source_type="ROADMAP"); db.add(course); db.flush()
    lessons=[]
    for rm in r.modules:
        cm=CourseModule(course_id=course.id,title=rm.title,description=rm.description,position=rm.position,estimated_minutes=rm.estimated_minutes); db.add(cm); db.flush()
        topics=rm.topics or rm.learning_objectives or [rm.title]
        for pos, topic in enumerate(topics[:4]):
            lesson=Lesson(module_id=cm.id,title=str(topic),summary=f"Learn the essential ideas behind {topic}.",learning_objectives=[str(topic)],position=pos,estimated_minutes=max(15,rm.estimated_minutes//max(1,len(topics)))); db.add(lesson); lessons.append(lesson)
    db.commit()
    # Search concurrently with a small cap. A failed provider leaves its lesson valid
    # and resource-free rather than blocking the complete course generation request.
    semaphore = asyncio.Semaphore(4)
    async def discover_for_lesson(lesson):
        async with semaphore:
            try:
                return lesson, await discover_resources(f"{lesson.title} {r.level} tutorial")
            except Exception:
                return lesson, []
    for lesson, resources in await asyncio.gather(*(discover_for_lesson(lesson) for lesson in lessons)):
        for resource in resources:
            db.add(LearningResource(lesson_id=lesson.id, **resource))
    record_activity(db, user.id, "COURSE_CREATED", f"Created course: {course.title}", "course", course.id); db.commit(); return serialize_course(course)


@router.post("/youtube/courses")
async def create_youtube_course(payload: dict, db: Session = Depends(get_db), user=Depends(current_user)):
    url = str(payload.get("url", "")).strip()
    level = str(payload.get("level", "beginner")).lower()
    if not url:
        raise HTTPException(422, "A YouTube video or playlist URL is required.")
    kind, videos = await youtube_course_videos(url)
    title = str(payload.get("title", "")).strip() or (videos[0]["title"] if kind == "video" else f"YouTube course: {videos[0]['author'] or 'playlist'}")
    objective = str(payload.get("objective", "")).strip() or f"Learn from the selected YouTube {kind}."
    course = Course(user_id=user.id, title=title[:255], description=f"A course built from {len(videos)} verified YouTube video{'s' if len(videos) != 1 else ''}.", objective=objective, level=level, estimated_hours=round(len(videos) * 0.5, 1), source_type="YOUTUBE_IMPORT")
    db.add(course)
    db.flush()
    # Keep source order. Grouping is deterministic and never invents a video or URL.
    group_size = 6
    for module_index, start in enumerate(range(0, len(videos), group_size)):
        group = videos[start:start + group_size]
        module = CourseModule(course_id=course.id, title=("Course videos" if len(videos) == 1 else f"Part {module_index + 1}"), description=f"Videos {start + 1}–{start + len(group)} from the selected YouTube source.", position=module_index, estimated_minutes=len(group) * 30)
        db.add(module)
        db.flush()
        for lesson_index, video in enumerate(group):
            lesson = Lesson(module_id=module.id, title=video["title"][:255], summary=video["description"][:1000] or "Learn with the attached YouTube resource.", learning_objectives=[video["title"][:255]], position=lesson_index, estimated_minutes=30)
            db.add(lesson)
            db.flush()
            db.add(LearningResource(lesson_id=lesson.id, type="video", title=video["title"][:512], url=f"https://www.youtube.com/watch?v={video['video_id']}", source="YouTube", description=video["description"][:5000], thumbnail_url=video["thumbnail_url"], author=video["author"], quality_score=100))
    record_activity(db, user.id, "YOUTUBE_COURSE_CREATED", f"Created YouTube course: {course.title}", "course", course.id, {"video_count": len(videos), "source_kind": kind})
    db.commit()
    return serialize_course(course)


@router.post("/roadmaps/{roadmap_id}/generate-youtube-course")
async def generate_youtube_course_from_roadmap(roadmap_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    roadmap = owned(db, Roadmap, roadmap_id, user)
    existing = db.query(Course).filter_by(user_id=user.id, roadmap_id=roadmap.id, source_type="YOUTUBE_ROADMAP").first()
    if existing:
        return serialize_course(existing)
    course = Course(user_id=user.id, roadmap_id=roadmap.id, title=f"{roadmap.title} · YouTube course", description="A topic-by-topic course using ranked, verified YouTube resources.", objective=roadmap.objective, level=roadmap.level, estimated_hours=roadmap.estimated_hours, source_type="YOUTUBE_ROADMAP")
    db.add(course); db.flush()
    lesson_topics: list[tuple[Lesson, str]] = []
    for roadmap_module in roadmap.modules:
        module = CourseModule(course_id=course.id, title=roadmap_module.title, description=roadmap_module.description, position=roadmap_module.position, estimated_minutes=roadmap_module.estimated_minutes)
        db.add(module); db.flush()
        topics = roadmap_module.topics or roadmap_module.learning_objectives or [roadmap_module.title]
        for position, topic in enumerate(topics[:4]):
            topic_text = str(topic)
            lesson = Lesson(module_id=module.id, title=topic_text[:255], summary=f"Learn {topic_text} with ranked YouTube resources selected for relevance, popularity, and engagement.", learning_objectives=[topic_text], position=position, estimated_minutes=max(15, roadmap_module.estimated_minutes // max(1, len(topics))))
            db.add(lesson); db.flush(); lesson_topics.append((lesson, topic_text))
    semaphore = asyncio.Semaphore(3)
    async def find_videos(lesson, topic):
        async with semaphore:
            return lesson, await youtube_topic_resources(topic, roadmap.level)
    try:
        discovered = await asyncio.gather(*(find_videos(lesson, topic) for lesson, topic in lesson_topics))
    except HTTPException:
        db.rollback()
        raise
    for lesson, resources in discovered:
        for resource in resources:
            db.add(LearningResource(lesson_id=lesson.id, **resource))
    record_activity(db, user.id, "YOUTUBE_ROADMAP_COURSE_CREATED", f"Saved YouTube course: {course.title}", "course", course.id, {"roadmap_id": roadmap.id, "topic_count": len(lesson_topics)})
    db.commit()
    return serialize_course(course)
def serialize_course(c):
    total=sum(len(m.lessons) for m in c.modules); complete=sum(1 for m in c.modules for l in m.lessons if l.status=="COMPLETED")
    return {"id":c.id,"title":c.title,"description":c.description,"objective":c.objective,"level":c.level,"source_type":c.source_type,"roadmap_id":c.roadmap_id,"document_ids":[link.document_id for link in c.document_links],"estimated_hours":c.estimated_hours,"progress_percent":round(100*complete/total) if total else 0,"modules":[{"id":m.id,"title":m.title,"description":m.description,"position":m.position,"lessons":[{"id":l.id,"title":l.title,"summary":l.summary,"position":l.position,"estimated_minutes":l.estimated_minutes,"status":l.status,"mastery_score":l.mastery_score} for l in m.lessons]} for m in c.modules]}
@router.get("/courses")
def courses(db:Session=Depends(get_db),user=Depends(current_user)): return [serialize_course(x) for x in db.query(Course).filter_by(user_id=user.id).all()]
@router.get("/courses/{course_id}")
def course(course_id:str,db:Session=Depends(get_db),user=Depends(current_user)): return serialize_course(owned(db,Course,course_id,user))
async def hydrate_document_lesson(lesson: Lesson, db: Session, user: User) -> LessonDocumentArticle | None:
    """Lazy, cached RAG article and YouTube discovery for a document-derived lesson."""
    course = lesson.module.course
    link = db.query(CourseDocument).join(Document).filter(CourseDocument.course_id == course.id, Document.user_id == user.id).first()
    if not link:
        return None
    article = lesson.document_article
    if not article:
        document = owned(db, Document, link.document_id, user)
        query = " ".join([lesson.title, *(lesson.learning_objectives or [])])
        embedding = (await AIService().embeddings([query]))[0]
        candidates = db.query(DocumentChunk).filter_by(document_id=document.id, user_id=user.id)
        if db.bind.dialect.name == "postgresql":
            ranked = candidates.order_by(DocumentChunk.embedding.cosine_distance(embedding)).limit(5).all()
        else:
            ranked = sorted(candidates.all(), key=lambda chunk: cosine(embedding, chunk.embedding), reverse=True)[:5]
        if not ranked:
            raise HTTPException(422, "No indexed content is available for this topic.")
        sources = [{"document_id": document.id, "filename": document.filename, "page": chunk.page_number, "snippet": chunk.content[:300]} for chunk in ranked]
        content = "\n\n".join(f"## {document.filename}, page {chunk.page_number}\n{chunk.content}" for chunk in ranked)
        article = LessonDocumentArticle(lesson_id=lesson.id, document_id=document.id, content=content, sources=sources)
        db.add(article)
    if not any(resource.source == "YouTube" for resource in lesson.resources) and settings.youtube_api_key:
        try:
            for resource in await youtube_topic_resources(lesson.title, course.level):
                db.add(LearningResource(lesson_id=lesson.id, **resource))
        except Exception:
            # A transient API failure must not prevent a learner opening their document material.
            pass
    db.commit(); db.refresh(article)
    return article


@router.get("/lessons/{lesson_id}")
async def lesson(lesson_id:str,db:Session=Depends(get_db),user=Depends(current_user)):
    l=db.query(Lesson).join(CourseModule).join(Course).filter(Lesson.id==lesson_id,Course.user_id==user.id).first()
    if not l: raise HTTPException(404,"Lesson not found.")
    article = await hydrate_document_lesson(l, db, user) if l.module.course.source_type == "DOCUMENT" else None
    return {"id":l.id,"title":l.title,"summary":l.summary,"explanation":l.explanation,"learning_objectives":l.learning_objectives,"estimated_minutes":l.estimated_minutes,"status":l.status,"document_article":({"content":article.content,"sources":article.sources} if article else None),"resources":[{"id":x.id,"type":x.type,"title":x.title,"url":x.url,"source":x.source,"description":x.description,"thumbnail_url":x.thumbnail_url} for x in l.resources]}
@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(lesson_id:str,db:Session=Depends(get_db),user=Depends(current_user)):
    l=db.query(Lesson).join(CourseModule).join(Course).filter(Lesson.id==lesson_id,Course.user_id==user.id).first()
    if not l: raise HTTPException(404,"Lesson not found.")
    l.status="COMPLETED"
    l.module.course.last_lesson_id = l.id
    record_activity(db, user.id, "LESSON_COMPLETED", f"Completed lesson: {l.title}", "lesson", l.id)
    db.commit()
    return {"status":l.status}


@router.post("/lessons/{lesson_id}/study-time")
def record_study_time(lesson_id: str, payload: dict, db: Session = Depends(get_db), user=Depends(current_user)):
    lesson = db.query(Lesson).join(CourseModule).join(Course).filter(Lesson.id == lesson_id, Course.user_id == user.id).first()
    if not lesson:
        raise HTTPException(404, "Lesson not found.")
    seconds = int(payload.get("seconds", 0))
    if seconds < 60:
        return {"recorded_minutes": 0}
    minutes = min(240, round(seconds / 60))
    record_activity(db, user.id, "LESSON_STUDIED", f"Studied lesson: {lesson.title}", "lesson", lesson.id, {"minutes": minutes})
    db.commit()
    return {"recorded_minutes": minutes}
@router.post("/lessons/{lesson_id}/tutor")
async def tutor(lesson_id:str,payload:dict,db:Session=Depends(get_db),user=Depends(current_user)):
    l=db.query(Lesson).join(CourseModule).join(Course).filter(Lesson.id==lesson_id,Course.user_id==user.id).first()
    if not l: raise HTTPException(404,"Lesson not found.")
    if not l.explanation: l.explanation=await AIService().text(f"Create a concise lesson for {l.title}. Include overview, core explanation, example, common mistake, mini check. Level: {l.module.course.level}.")
    question=payload.get("question", "Explain this lesson simply.")
    answer=await AIService().text(f"You are EduMind's contextual tutor. Lesson: {l.title}\nLesson content: {l.explanation}\nQuestion: {question}\nBe concise, instructional and use an example when helpful.",.55); db.commit(); return {"answer":answer,"sources":[]}

QUIZ_SCHEMA={"questions":[{"question":"string","options":["a","b","c","d"],"correct_answer":0,"concept":"string","difficulty":2,"explanation":"string"}]}
@router.post("/lessons/{lesson_id}/quiz")
async def lesson_quiz(lesson_id:str,db:Session=Depends(get_db),user=Depends(current_user)):
    l=db.query(Lesson).join(CourseModule).join(Course).filter(Lesson.id==lesson_id,Course.user_id==user.id).first()
    if not l: raise HTTPException(404,"Lesson not found.")
    existing=db.query(Quiz).filter_by(user_id=user.id,lesson_id=l.id).first()
    if existing: return quiz_public(existing)
    material = l.explanation or l.summary or "\n".join(l.learning_objectives or []) or l.title
    data=await AIService().structured(f"Create five multiple-choice questions based only on this lesson material. Include exactly four options and zero-indexed correct_answer.\nLESSON: {l.title}\nMATERIAL:\n{material}",QUIZ_SCHEMA)
    valid = [item for item in data.get("questions", []) if isinstance(item, dict) and len(item.get("options", [])) == 4 and str(item.get("question", "")).strip() and 0 <= int(item.get("correct_answer", -1)) < 4]
    if not valid: raise HTTPException(502, "AI did not produce valid quiz questions. Please try again.")
    quiz=Quiz(user_id=user.id,lesson_id=l.id,title=f"{l.title} quiz"); db.add(quiz); db.flush()
    for q in valid:
        db.add(QuizQuestion(quiz_id=quiz.id,question=str(q["question"])[:4000],options=q["options"],correct_answer=int(q["correct_answer"]),concept=str(q.get("concept") or l.title)[:255],difficulty=max(1,min(3,int(q.get("difficulty",2)))),explanation=str(q.get("explanation") or "Review the lesson material.")))
    db.commit(); return quiz_public(quiz)
def quiz_public(q): return {"id":q.id,"title":q.title,"questions":[{"id":x.id,"question":x.question,"question_type":x.question_type,"options":x.options,"concept":x.concept,"difficulty":x.difficulty} for x in q.questions]}
@router.post("/quizzes/{quiz_id}/attempt")
def submit_quiz(quiz_id:str,payload:dict,db:Session=Depends(get_db),user=Depends(current_user)):
    q=db.query(Quiz).filter_by(id=quiz_id,user_id=user.id).first()
    if not q: raise HTTPException(404,"Quiz not found.")
    answers=payload.get("answers",{})
    if not isinstance(answers, dict): raise HTTPException(422, "answers must be an object keyed by question ID.")
    missing = [question.id for question in q.questions if question.id not in answers]
    if missing: raise HTTPException(422, "Answer every question before submitting.")
    attempt_record = QuizAttempt(quiz_id=q.id, user_id=user.id, total=len(q.questions)); db.add(attempt_record); db.flush()
    results=[]; correct=0
    for question in q.questions:
        try: selected = int(answers[question.id])
        except (TypeError, ValueError): raise HTTPException(422, "Each answer must be a valid option index.")
        if selected < 0 or selected >= len(question.options): raise HTTPException(422, "Each answer must be a valid option index.")
        ok=selected==question.correct_answer; correct+=int(ok)
        db.add(QuizAnswer(attempt_id=attempt_record.id, question_id=question.id, selected_answer=selected, is_correct=ok))
        key="-".join("".join(c.lower() if c.isalnum() else " " for c in question.concept).split())
        mastery=db.query(ConceptMastery).filter_by(user_id=user.id,concept_key=key,lesson_id=q.lesson_id).first()
        if not mastery: mastery=ConceptMastery(user_id=user.id,concept_key=key,display_name=question.concept,lesson_id=q.lesson_id,score=0,attempt_count=0,correct_count=0); db.add(mastery)
        attempt=100 if ok else 0; mastery.score=.7*mastery.score+.3*attempt; mastery.attempt_count+=1; mastery.correct_count+=ok
        results.append({"question_id":question.id,"correct":ok,"correct_answer":question.correct_answer,"explanation":question.explanation})
    if q.lesson_id:
        lesson=db.get(Lesson,q.lesson_id); lesson.mastery_score=round(100*correct/max(1,len(q.questions)))
    attempt_record.score = correct
    record_activity(db, user.id, "QUIZ_COMPLETED", f"Completed quiz: {q.title}", "quiz", q.id, {"attempt_id": attempt_record.id, "score": correct, "total": len(q.questions)})
    db.commit(); return {"attempt_id": attempt_record.id, "score":correct,"total":len(q.questions),"results":results}


@router.get("/quizzes/{quiz_id}/attempts")
def quiz_attempts(quiz_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    quiz = db.query(Quiz).filter_by(id=quiz_id, user_id=user.id).first()
    if not quiz: raise HTTPException(404, "Quiz not found.")
    return [{"id": attempt.id, "score": attempt.score, "total": attempt.total, "created_at": attempt.created_at, "answers": [{"question_id": answer.question_id, "selected_answer": answer.selected_answer, "correct": answer.is_correct} for answer in attempt.answers]} for attempt in quiz.attempts]
@router.post("/lessons/{lesson_id}/flashcards")
async def lesson_cards(lesson_id:str,db:Session=Depends(get_db),user=Depends(current_user)):
    l=db.query(Lesson).join(CourseModule).join(Course).filter(Lesson.id==lesson_id,Course.user_id==user.id).first()
    if not l: raise HTTPException(404,"Lesson not found.")
    cards=db.query(Flashcard).filter_by(user_id=user.id,lesson_id=l.id).all()
    if not cards:
        material = l.explanation or l.summary or "\n".join(l.learning_objectives or []) or l.title
        data=await AIService().structured(f"Create 6 concise learning flashcards based only on this lesson. Each card needs front, back, and concept.\nLESSON: {l.title}\nMATERIAL:\n{material}",{"cards":[{"front":"question","back":"answer","concept":"string"}]})
        valid = [item for item in data.get("cards", []) if isinstance(item, dict) and str(item.get("front", "")).strip() and str(item.get("back", "")).strip()]
        if not valid: raise HTTPException(502, "AI did not produce valid flashcards. Please try again.")
        for item in valid[:12]:
            card=Flashcard(user_id=user.id,lesson_id=l.id,front=str(item["front"])[:4000],back=str(item["back"])[:6000],concept=str(item.get("concept") or l.title)[:255]); db.add(card); db.flush(); db.add(FlashcardProgress(flashcard_id=card.id,user_id=user.id))
        db.commit(); cards=db.query(Flashcard).filter_by(user_id=user.id,lesson_id=l.id).all()
    return [{"id":c.id,"front":c.front,"back":c.back,"concept":c.concept} for c in cards]
@router.get("/flashcards/due")
def due_cards(db:Session=Depends(get_db),user=Depends(current_user)):
    now=datetime.now(timezone.utc); cards=db.query(Flashcard).join(FlashcardProgress).filter(Flashcard.user_id==user.id,FlashcardProgress.next_review_at<=now).all(); return [{"id":c.id,"front":c.front,"back":c.back,"concept":c.concept} for c in cards]
@router.post("/flashcards/{card_id}/review")
def review(card_id:str,payload:dict,db:Session=Depends(get_db),user=Depends(current_user)):
    card=db.query(Flashcard).filter_by(id=card_id,user_id=user.id).first(); rating=payload.get("rating")
    if not card: raise HTTPException(404,"Flashcard not found.")
    if rating not in {"again","hard","good","easy"}: raise HTTPException(422,"Rating must be again, hard, good, or easy.")
    next_review(card.progress,rating); record_activity(db, user.id, "FLASHCARD_REVIEWED", f"Reviewed flashcard: {card.concept}", "flashcard", card.id, {"rating": rating}); db.commit(); return {"next_review_at":card.progress.next_review_at}

@router.post("/study-plans")
def create_plan(payload:dict,db:Session=Depends(get_db),user=Depends(current_user)):
    deadline=date.fromisoformat(payload["deadline"]); minutes=max(15,int(payload.get("minutes_per_day",30))); topics=payload.get("topics",[])
    if deadline < date.today() or not topics: raise HTTPException(422,"Provide a future deadline and at least one topic.")
    plan=StudyPlan(user_id=user.id,title=payload.get("title","Study plan"),goal=payload.get("goal","Exam preparation"),deadline=deadline,minutes_per_day=minutes); db.add(plan); db.flush(); days=max(1,(deadline-date.today()).days)
    for i,topic in enumerate(topics):
        when=date.today()+timedelta(days=min(days-1,round(i*(days-1)/max(1,len(topics)-1)))); db.add(StudyTask(study_plan_id=plan.id,date=when,title=f"Study {topic}",task_type="STUDY",estimated_minutes=minutes)); db.add(StudyTask(study_plan_id=plan.id,date=min(deadline,when+timedelta(days=1)),title=f"Quiz {topic}",task_type="QUIZ",estimated_minutes=min(15,minutes)))
    record_activity(db, user.id, "STUDY_PLAN_CREATED", f"Created study plan: {plan.title}", "study_plan", plan.id); db.commit(); return {"id":plan.id,"title":plan.title,"deadline":plan.deadline,"tasks":[{"id":x.id,"date":x.date,"title":x.title,"task_type":x.task_type,"estimated_minutes":x.estimated_minutes,"status":x.status} for x in plan.tasks]}


def serialize_plan(plan: StudyPlan):
    return {"id": plan.id, "title": plan.title, "goal": plan.goal, "deadline": plan.deadline, "minutes_per_day": plan.minutes_per_day, "tasks": [{"id": task.id, "date": task.date, "title": task.title, "task_type": task.task_type, "estimated_minutes": task.estimated_minutes, "status": task.status} for task in plan.tasks]}


@router.get("/study-plans")
def study_plans(db: Session = Depends(get_db), user=Depends(current_user)):
    return [serialize_plan(plan) for plan in db.query(StudyPlan).filter_by(user_id=user.id).order_by(StudyPlan.created_at.desc()).all()]


@router.patch("/study-tasks/{task_id}")
def update_study_task(task_id: str, payload: dict, db: Session = Depends(get_db), user=Depends(current_user)):
    task = db.query(StudyTask).join(StudyPlan).filter(StudyTask.id == task_id, StudyPlan.user_id == user.id).first()
    if not task:
        raise HTTPException(404, "Study task not found.")
    status = str(payload.get("status", "")).upper()
    if status not in {"PENDING", "COMPLETED"}:
        raise HTTPException(422, "status must be PENDING or COMPLETED.")
    task.status = status
    if status == "COMPLETED":
        record_activity(db, user.id, "STUDY_TASK_COMPLETED", f"Completed planned task: {task.title}", "study_task", task.id)
    db.commit()
    return {"id": task.id, "status": task.status}


def learning_streak(activities: list[LearningActivity]) -> int:
    """Count consecutive UTC calendar days with a meaningful learning event."""
    days = {item.created_at.date() for item in activities if item.created_at}
    streak = 0
    cursor = datetime.now(timezone.utc).date()
    # A learner who studied yesterday still has an active streak today.
    if cursor not in days:
        cursor -= timedelta(days=1)
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user=Depends(current_user)):
    courses = db.query(Course).filter_by(user_id=user.id).all()
    activities = db.query(LearningActivity).filter_by(user_id=user.id).order_by(LearningActivity.created_at.desc()).limit(10).all()
    due = db.query(Flashcard).join(FlashcardProgress).filter(
        Flashcard.user_id == user.id,
        FlashcardProgress.next_review_at <= datetime.now(timezone.utc),
    ).count()
    weak = db.query(ConceptMastery).filter_by(user_id=user.id).order_by(ConceptMastery.score).limit(5).all()
    completed = sum(1 for course in courses for module in course.modules for lesson in module.lessons if lesson.status == "COMPLETED")
    resume = None
    for course in courses:
        lessons = [lesson for module in course.modules for lesson in module.lessons]
        candidate = next((lesson for lesson in lessons if lesson.id == course.last_lesson_id), None)
        candidate = candidate or next((lesson for lesson in lessons if lesson.status != "COMPLETED"), None)
        if candidate:
            resume = {"course_id": course.id, "course_title": course.title, "lesson_id": candidate.id, "lesson_title": candidate.title}
            break
    if due:
        recommendation = {"title": f"Review {due} due flashcard{'s' if due != 1 else ''}", "reason": "Spaced review is due today.", "kind": "review"}
    elif weak:
        recommendation = {"title": f"Practice {weak[0].display_name}", "reason": f"Your current mastery is {round(weak[0].score)}%.", "kind": "weak_concept"}
    elif resume:
        recommendation = {"title": f"Continue {resume['lesson_title']}", "reason": f"It is the next lesson in {resume['course_title']}.", "kind": "lesson"}
    else:
        recommendation = {"title": "Create your first roadmap", "reason": "Tell EduMind what you want to learn.", "kind": "roadmap"}
    return {
        "stats": {"courses_in_progress": len(courses), "due_reviews": due, "lessons_completed": completed, "learning_streak": learning_streak(activities)},
        "continue_learning": resume,
        "weak_concepts": [{"name": item.display_name, "score": round(item.score)} for item in weak],
        "recommendation": recommendation,
        "recent_activity": [{"id": item.id, "type": item.activity_type, "title": item.title, "created_at": item.created_at} for item in activities],
    }

@router.get("/progress/overview")
def progress(db:Session=Depends(get_db),user=Depends(current_user)):
    courses=db.query(Course).filter_by(user_id=user.id).all(); due=db.query(Flashcard).join(FlashcardProgress).filter(Flashcard.user_id==user.id,FlashcardProgress.next_review_at<=datetime.now(timezone.utc)).count(); weak=db.query(ConceptMastery).filter_by(user_id=user.id).order_by(ConceptMastery.score).limit(5).all()
    return {"courses_in_progress":len(courses),"due_reviews":due,"lessons_completed":sum(1 for c in courses for m in c.modules for l in m.lessons if l.status=="COMPLETED"),"weak_concepts":[{"name":x.display_name,"score":round(x.score)} for x in weak],"recommended_next":("Review "+weak[0].display_name if weak else "Start your next lesson")}


@router.get("/progress/analytics")
def analytics(db: Session = Depends(get_db), user=Depends(current_user)):
    today = datetime.now(timezone.utc).date()
    activities = db.query(LearningActivity).filter_by(user_id=user.id).all()
    activity_by_day = {today - timedelta(days=offset): 0 for offset in range(6, -1, -1)}
    for item in activities:
        if item.created_at and item.created_at.date() in activity_by_day:
            activity_by_day[item.created_at.date()] += 1
    concepts = db.query(ConceptMastery).filter_by(user_id=user.id).all()
    quizzes = [item for item in activities if item.activity_type == "QUIZ_COMPLETED"]
    answered = sum(int(item.metadata_json.get("total", 0)) for item in quizzes)
    correct = sum(int(item.metadata_json.get("score", 0)) for item in quizzes)
    return {
        "learning_streak": learning_streak(activities),
        "lessons_completed": sum(1 for item in activities if item.activity_type == "LESSON_COMPLETED"),
        "mastered_concepts": sum(1 for item in concepts if item.score >= 85),
        "quiz_accuracy": round((correct / answered) * 100) if answered else None,
        "weekly_activity": [{"date": day.isoformat(), "count": count} for day, count in activity_by_day.items()],
        "strongest_concepts": [{"name": item.display_name, "score": round(item.score)} for item in sorted(concepts, key=lambda item: item.score, reverse=True)[:5]],
        "weak_concepts": [{"name": item.display_name, "score": round(item.score)} for item in sorted(concepts, key=lambda item: item.score)[:5]],
    }
