import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadDocument } from '../api'

export default function Upload() {
  const [file, setFile] = useState(null)
  const [subject, setSubject] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a PDF file')
      return
    }

    setError('')
    setLoading(true)

    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('subject', subject)

      await uploadDocument(formData)
      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <nav className="bg-gray-900 border-b border-gray-800 px-6 py-4 flex justify-between items-center">
        <h1 className="text-xl font-bold text-blue-400">EduMind</h1>
        <button
          onClick={() => navigate('/dashboard')}
          className="text-gray-400 hover:text-white text-sm"
        >
          ← Back
        </button>
      </nav>

      <div className="max-w-xl mx-auto px-6 py-12">
        <h2 className="text-2xl font-bold mb-8">Upload a PDF</h2>

        {error && (
          <div className="bg-red-500/10 border border-red-500/20 text-red-400 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        <div className="space-y-6">
          <div>
            <label className="block text-gray-400 text-sm mb-2">
              PDF File
            </label>
            <input
              type="file"
              accept=".pdf"
              onChange={(e) => setFile(e.target.files[0])}
              className="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 text-white file:mr-4 file:py-1 file:px-3 file:rounded file:border-0 file:bg-blue-600 file:text-white file:text-sm cursor-pointer"
            />
            {file && (
              <p className="text-gray-400 text-sm mt-2">
                Selected: {file.name}
              </p>
            )}
          </div>

          <div>
            <label className="block text-gray-400 text-sm mb-2">
              Subject (optional)
            </label>
            <input
              type="text"
              placeholder="e.g. Physics, History, Biology"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              className="w-full bg-gray-800 text-white px-4 py-3 rounded-lg border border-gray-700 focus:outline-none focus:border-blue-500"
            />
          </div>

          <button
            onClick={handleUpload}
            disabled={loading}
            className="w-full bg-blue-600 hover:bg-blue-700 text-white py-3 rounded-lg font-semibold transition-colors disabled:opacity-50"
          >
            {loading ? 'Uploading and processing...' : 'Upload PDF'}
          </button>
        </div>
      </div>
    </div>
  )
}