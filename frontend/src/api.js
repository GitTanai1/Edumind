import axios from 'axios'

const api = axios.create({
  baseURL: '/',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const registerUser = (email, password) =>
  api.post('/auth/register', { email, password })

export const loginUser = (email, password) =>
  api.post('/auth/login', { email, password })

export const uploadDocument = (formData) =>
  api.post('/documents/upload', formData)

export const getDocuments = () =>
  api.get('/documents/')

export const deleteDocument = (id) =>
  api.delete(`/documents/${id}`)

export const askQuestion = (document_id, question) =>
  api.post('/qa/ask', { document_id, question })

export const getHistory = (document_id) =>
  api.get(`/qa/history/${document_id}`)

export const getSummary = (document_id) =>
  api.post(`/qa/summary/${document_id}`)

export const getQuiz = (document_id) =>
  api.post(`/qa/quiz/${document_id}`)

export const getFlashcards = (document_id) =>
  api.post(`/qa/flashcards/${document_id}`)

export default api