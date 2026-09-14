import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector
from app.db import Base
from app.core.config import get_settings


def utcnow(): return datetime.now(timezone.utc)
def uid(): return str(uuid.uuid4())
embedding_type = Vector(get_settings().embedding_dimensions).with_variant(JSON, "sqlite")


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    clerk_user_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255))
    display_name: Mapped[str | None] = mapped_column(String(255))
    avatar_url: Mapped[str | None] = mapped_column(String(2048))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    preferences = relationship("UserPreference", cascade="all, delete-orphan", uselist=False, back_populates="user")
    activities = relationship("LearningActivity", cascade="all, delete-orphan", back_populates="user")


class UserPreference(Base):
    __tablename__ = "user_preferences"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    daily_goal_minutes: Mapped[int] = mapped_column(Integer, default=30)
    reminders_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    preferred_difficulty: Mapped[str] = mapped_column(String(40), default="beginner")
    preferred_resource_type: Mapped[str] = mapped_column(String(40), default="balanced")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    user = relationship("User", back_populates="preferences")


class LearningActivity(Base):
    __tablename__ = "learning_activities"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    activity_type: Mapped[str] = mapped_column(String(50), index=True)
    title: Mapped[str] = mapped_column(String(512))
    context_type: Mapped[str | None] = mapped_column(String(40))
    context_id: Mapped[str | None] = mapped_column(String(36), index=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    user = relationship("User", back_populates="activities")


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    filename: Mapped[str] = mapped_column(String(512))
    storage_path: Mapped[str] = mapped_column(String(1024), unique=True)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/pdf")
    size_bytes: Mapped[int] = mapped_column(Integer)
    subject: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(24), default="UPLOADED", index=True)
    total_chunks: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    chunks = relationship("DocumentChunk", cascade="all, delete-orphan", back_populates="document")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    page_number: Mapped[int | None] = mapped_column(Integer)
    section: Mapped[str | None] = mapped_column(String(255))
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    # PostgreSQL uses pgvector; SQLite gets a JSON fallback strictly for local development.
    embedding: Mapped[list | None] = mapped_column(embedding_type)
    document = relationship("Document", back_populates="chunks")
    __table_args__ = (UniqueConstraint("document_id", "chunk_index", name="uq_document_chunk_index"),)


class Roadmap(Base):
    __tablename__ = "roadmaps"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(255)); objective: Mapped[str] = mapped_column(Text)
    goal: Mapped[str] = mapped_column(String(80)); level: Mapped[str] = mapped_column(String(40))
    estimated_hours: Mapped[float] = mapped_column(Float, default=0); status: Mapped[str] = mapped_column(String(30), default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    modules = relationship("RoadmapModule", cascade="all, delete-orphan", back_populates="roadmap", order_by="RoadmapModule.position")


class RoadmapModule(Base):
    __tablename__ = "roadmap_modules"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    roadmap_id: Mapped[str] = mapped_column(ForeignKey("roadmaps.id"), index=True)
    title: Mapped[str] = mapped_column(String(255)); description: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer); difficulty: Mapped[int] = mapped_column(Integer, default=1)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=60); status: Mapped[str] = mapped_column(String(30), default="AVAILABLE")
    mastery_score: Mapped[float] = mapped_column(Float, default=0); prerequisites: Mapped[list] = mapped_column(JSON, default=list)
    learning_objectives: Mapped[list] = mapped_column(JSON, default=list); topics: Mapped[list] = mapped_column(JSON, default=list)
    roadmap = relationship("Roadmap", back_populates="modules")


class Course(Base):
    __tablename__ = "courses"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True); roadmap_id: Mapped[str | None] = mapped_column(ForeignKey("roadmaps.id"))
    title: Mapped[str] = mapped_column(String(255)); description: Mapped[str] = mapped_column(Text); objective: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(40)); estimated_hours: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", index=True); source_type: Mapped[str] = mapped_column(String(40), default="ROADMAP", index=True); last_lesson_id: Mapped[str | None] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    modules = relationship("CourseModule", cascade="all, delete-orphan", back_populates="course", order_by="CourseModule.position")
    document_links = relationship("CourseDocument", cascade="all, delete-orphan", back_populates="course")


class CourseModule(Base):
    __tablename__ = "course_modules"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); course_id: Mapped[str] = mapped_column(ForeignKey("courses.id"), index=True)
    title: Mapped[str] = mapped_column(String(255)); description: Mapped[str] = mapped_column(Text); position: Mapped[int] = mapped_column(Integer); estimated_minutes: Mapped[int] = mapped_column(Integer)
    course = relationship("Course", back_populates="modules"); lessons = relationship("Lesson", cascade="all, delete-orphan", back_populates="module", order_by="Lesson.position")


class Lesson(Base):
    __tablename__ = "lessons"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); module_id: Mapped[str] = mapped_column(ForeignKey("course_modules.id"), index=True)
    title: Mapped[str] = mapped_column(String(255)); summary: Mapped[str | None] = mapped_column(Text); explanation: Mapped[str | None] = mapped_column(Text)
    learning_objectives: Mapped[list] = mapped_column(JSON, default=list); position: Mapped[int] = mapped_column(Integer); estimated_minutes: Mapped[int] = mapped_column(Integer, default=30)
    mastery_score: Mapped[float] = mapped_column(Float, default=0); status: Mapped[str] = mapped_column(String(30), default="AVAILABLE")
    module = relationship("CourseModule", back_populates="lessons"); resources = relationship("LearningResource", cascade="all, delete-orphan", back_populates="lesson")
    document_article = relationship("LessonDocumentArticle", cascade="all, delete-orphan", back_populates="lesson", uselist=False)


class CourseDocument(Base):
    __tablename__ = "course_documents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id"), index=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    course = relationship("Course", back_populates="document_links")
    __table_args__ = (UniqueConstraint("course_id", "document_id", name="uq_course_document"),)


class LessonDocumentArticle(Base):
    __tablename__ = "lesson_document_articles"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id"), unique=True, index=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    content: Mapped[str] = mapped_column(Text)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    lesson = relationship("Lesson", back_populates="document_article")


class LearningResource(Base):
    __tablename__ = "learning_resources"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id"), index=True)
    type: Mapped[str] = mapped_column(String(30)); title: Mapped[str] = mapped_column(String(512)); url: Mapped[str] = mapped_column(String(2048)); source: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text); duration_seconds: Mapped[int | None] = mapped_column(Integer); thumbnail_url: Mapped[str | None] = mapped_column(String(2048)); author: Mapped[str | None] = mapped_column(String(255)); quality_score: Mapped[float] = mapped_column(Float, default=0)
    lesson = relationship("Lesson", back_populates="resources")


class Quiz(Base):
    __tablename__ = "quizzes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    lesson_id: Mapped[str | None] = mapped_column(ForeignKey("lessons.id"), index=True); document_id: Mapped[str | None] = mapped_column(ForeignKey("documents.id"), index=True)
    title: Mapped[str] = mapped_column(String(255)); created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    questions = relationship("QuizQuestion", cascade="all, delete-orphan", back_populates="quiz")
    attempts = relationship("QuizAttempt", cascade="all, delete-orphan", back_populates="quiz", order_by="QuizAttempt.created_at.desc()")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); quiz_id: Mapped[str] = mapped_column(ForeignKey("quizzes.id"), index=True)
    question: Mapped[str] = mapped_column(Text); question_type: Mapped[str] = mapped_column(String(30), default="multiple_choice"); options: Mapped[list] = mapped_column(JSON, default=list)
    correct_answer: Mapped[int] = mapped_column(Integer); concept: Mapped[str] = mapped_column(String(255)); difficulty: Mapped[int] = mapped_column(Integer, default=2); explanation: Mapped[str] = mapped_column(Text)
    quiz = relationship("Quiz", back_populates="questions")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    quiz_id: Mapped[str] = mapped_column(ForeignKey("quizzes.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    quiz = relationship("Quiz", back_populates="attempts")
    answers = relationship("QuizAnswer", cascade="all, delete-orphan", back_populates="attempt")


class QuizAnswer(Base):
    __tablename__ = "quiz_answers"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    attempt_id: Mapped[str] = mapped_column(ForeignKey("quiz_attempts.id"), index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("quiz_questions.id"), index=True)
    selected_answer: Mapped[int | None] = mapped_column(Integer)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    attempt = relationship("QuizAttempt", back_populates="answers")
    __table_args__ = (UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),)


class Flashcard(Base):
    __tablename__ = "flashcards"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    lesson_id: Mapped[str | None] = mapped_column(ForeignKey("lessons.id"), index=True); document_id: Mapped[str | None] = mapped_column(ForeignKey("documents.id"), index=True)
    front: Mapped[str] = mapped_column(Text); back: Mapped[str] = mapped_column(Text); concept: Mapped[str] = mapped_column(String(255)); created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    progress = relationship("FlashcardProgress", cascade="all, delete-orphan", uselist=False, back_populates="flashcard")


class FlashcardProgress(Base):
    __tablename__ = "flashcard_progress"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); flashcard_id: Mapped[str] = mapped_column(ForeignKey("flashcards.id"), unique=True, index=True); user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    difficulty: Mapped[float] = mapped_column(Float, default=2.5); stability: Mapped[float] = mapped_column(Float, default=1); review_count: Mapped[int] = mapped_column(Integer, default=0); success_count: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True)); next_review_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    flashcard = relationship("Flashcard", back_populates="progress")


class ConceptMastery(Base):
    __tablename__ = "concept_mastery"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True); concept_key: Mapped[str] = mapped_column(String(255), index=True)
    display_name: Mapped[str] = mapped_column(String(255)); course_id: Mapped[str | None] = mapped_column(String(36)); lesson_id: Mapped[str | None] = mapped_column(String(36)); score: Mapped[float] = mapped_column(Float, default=0); attempt_count: Mapped[int] = mapped_column(Integer, default=0); correct_count: Mapped[int] = mapped_column(Integer, default=0); updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    __table_args__ = (UniqueConstraint("user_id", "concept_key", "lesson_id", name="uq_user_concept_lesson"),)


class StudyPlan(Base):
    __tablename__ = "study_plans"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True); title: Mapped[str] = mapped_column(String(255)); goal: Mapped[str] = mapped_column(Text); deadline: Mapped[Date] = mapped_column(Date); minutes_per_day: Mapped[int] = mapped_column(Integer); created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    tasks = relationship("StudyTask", cascade="all, delete-orphan", back_populates="plan", order_by="StudyTask.date")


class StudyTask(Base):
    __tablename__ = "study_tasks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid); study_plan_id: Mapped[str] = mapped_column(ForeignKey("study_plans.id"), index=True); date: Mapped[Date] = mapped_column(Date, index=True); title: Mapped[str] = mapped_column(String(512)); task_type: Mapped[str] = mapped_column(String(40)); estimated_minutes: Mapped[int] = mapped_column(Integer); status: Mapped[str] = mapped_column(String(30), default="PENDING")
    plan = relationship("StudyPlan", back_populates="tasks")
