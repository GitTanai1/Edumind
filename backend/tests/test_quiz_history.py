import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api import quiz_attempts, submit_quiz
from app.db import Base
from app.models import Quiz, QuizAnswer, QuizAttempt, QuizQuestion, User


@pytest.fixture()
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()


def test_quiz_grading_coerces_browser_answer_and_persists_history(db):
    user = User(clerk_user_id="user_quiz_history")
    db.add(user); db.flush()
    quiz = Quiz(user_id=user.id, title="Set theory")
    db.add(quiz); db.flush()
    question = QuizQuestion(quiz_id=quiz.id, question="Which is empty?", options=["A", "B", "C", "D"], correct_answer=2, concept="sets", explanation="C is the expected option.")
    db.add(question); db.commit()

    response = submit_quiz(quiz.id, {"answers": {question.id: "2"}}, db, user)

    assert response["score"] == 1
    assert db.query(QuizAttempt).filter_by(quiz_id=quiz.id, user_id=user.id).count() == 1
    answer = db.query(QuizAnswer).one()
    assert answer.selected_answer == 2 and answer.is_correct is True
    history = quiz_attempts(quiz.id, db, user)
    assert history[0]["score"] == 1 and history[0]["answers"][0]["correct"] is True


def test_quiz_grading_rejects_incomplete_submission(db):
    user = User(clerk_user_id="user_incomplete_quiz")
    db.add(user); db.flush()
    quiz = Quiz(user_id=user.id, title="Incomplete")
    db.add(quiz); db.flush(); db.add(QuizQuestion(quiz_id=quiz.id, question="Q", options=["A", "B", "C", "D"], correct_answer=0, concept="topic", explanation="A")); db.commit()
    with pytest.raises(HTTPException) as error:
        submit_quiz(quiz.id, {"answers": {}}, db, user)
    assert error.value.status_code == 422
