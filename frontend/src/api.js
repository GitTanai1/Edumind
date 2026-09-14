import axios from 'axios';

const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
const api = axios.create({ baseURL, timeout: 60000 });

export const setTokenGetter = (getToken) => {
  api.interceptors.request.clear();
  api.interceptors.request.use(async (config) => {
    const token = await getToken();
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
  });
};

// These are intentionally direct calls: failed provider/backend work must be visible,
// rather than replaced by fabricated courses, answers, scores, or documents.
export const getCourses = () => api.get('/courses');
export const getCourse = (id) => api.get(`/courses/${id}`);
export const getRoadmaps = () => api.get('/roadmaps');
export const getRoadmap = (id) => api.get(`/roadmaps/${id}`);
export const getDocuments = () => api.get('/documents');
export const getProgress = () => api.get('/progress/overview');
export const getAnalytics = () => api.get('/progress/analytics');
export const getDashboard = () => api.get('/dashboard');
export const getPersonalDashboard = () => api.get('/users/me/dashboard');
export const getPreferences = () => api.get('/users/me/preferences');
export const updatePreferences = (preferences) => api.put('/users/me/preferences', preferences);
export const createRoadmap = (data) => api.post('/roadmaps', data);
export const generateCourse = (roadmapId) => api.post(`/roadmaps/${roadmapId}/generate-course`);
export const generateYoutubeCourseFromRoadmap = (roadmapId) => api.post(`/roadmaps/${roadmapId}/generate-youtube-course`);
export const createYoutubeCourse = (data) => api.post('/youtube/courses', data);
export const getLesson = (id) => api.get(`/lessons/${id}`);
export const tutor = (id, question) => api.post(`/lessons/${id}/tutor`, { question });
export const completeLesson = (id) => api.post(`/lessons/${id}/complete`);
export const recordStudyTime = (id, seconds) => api.post(`/lessons/${id}/study-time`, { seconds });
export const lessonQuiz = (id) => api.post(`/lessons/${id}/quiz`);
export const submitQuiz = (id, answers) => api.post(`/quizzes/${id}/attempt`, { answers });
export const getQuizAttempts = (id) => api.get(`/quizzes/${id}/attempts`);
export const generateDocumentCourse = (id, data = {}) => api.post(`/documents/${id}/generate-course`, data);
export const lessonCards = (id) => api.post(`/lessons/${id}/flashcards`);
export const dueCards = () => api.get('/flashcards/due');
export const reviewCard = (id, rating) => api.post(`/flashcards/${id}/review`, { rating });
export const uploadDocument = (data) => api.post('/documents', data);
export const askDocument = (id, question) => api.post(`/documents/${id}/ask`, { question });
export const documentQuiz = (id) => api.post(`/documents/${id}/quiz`);
export const documentFlashcards = (id) => api.post(`/documents/${id}/flashcards`);
export const extractSyllabus = (id) => api.post(`/documents/${id}/syllabus`);
export const createStudyPlan = (data) => api.post('/study-plans', data);
export const getStudyPlans = () => api.get('/study-plans');
export const updateStudyTask = (id, status) => api.patch(`/study-tasks/${id}`, { status });

export default api;
