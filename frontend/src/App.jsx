import { useMemo, useRef, useState } from 'react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

function App() {
  const fileInputRef = useRef(null)
  const [files, setFiles] = useState([])
  const [text, setText] = useState('')
  const [age, setAge] = useState('')
  const [sex, setSex] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const canSubmit = useMemo(() => text.trim() || files.length > 0, [text, files])

  const handleFiles = (list) => {
    const incoming = Array.from(list || [])
    if (!incoming.length) return

    // Create preview URLs for images
    const newFiles = incoming.map(file => {
      // Check if image
      if (file.type.startsWith('image/')) {
        file.preview = URL.createObjectURL(file)
      }
      return file
    })

    setFiles((prev) => [...prev, ...newFiles])
  }

  const handleDrop = (event) => {
    event.preventDefault()
    handleFiles(event.dataTransfer.files)
  }

  const preventDefault = (event) => event.preventDefault()

  const removeFile = (target) => {
    setFiles((prev) => prev.filter((file) => file !== target))
    if (target.preview) {
      URL.revokeObjectURL(target.preview)
    }
  }

  const handleReset = () => {
    setFiles([])
    setText('')
    setAge('')
    setSex('')
    setResult(null)
    setError('')
    // Clean up previews
    files.forEach(f => f.preview && URL.revokeObjectURL(f.preview))
  }

  const handleCopy = () => {
    if (!result?.report?.raw_report) return
    navigator.clipboard.writeText(result.report.raw_report)
    alert('Full report copied to clipboard!')
  }

  const handleAnalyze = async () => {
    setError('')
    setResult(null)

    if (!canSubmit) {
      setError('Add text or upload at least one supported file.')
      return
    }

    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))
    if (text.trim()) formData.append('text', text.trim())

    const meta = {}
    if (age) {
      const parsedAge = Number(age)
      if (Number.isNaN(parsedAge)) {
        setError('Age must be a number.')
        return
      }
      meta.age = parsedAge
    }
    if (sex) meta.sex = sex
    if (Object.keys(meta).length) {
      formData.append('metadata', JSON.stringify(meta))
    }

    setLoading(true)
    try {
      const response = await fetch(`${API_BASE}/analyze`, {
        method: 'POST',
        body: formData,
      })

      const payload = await response.json().catch(() => null)
      if (!response.ok) {
        throw new Error(payload?.detail || 'Request failed. Ensure backend is running.')
      }

      setResult(payload)
    } catch (err) {
      setError(err.message || 'Unexpected error')
    } finally {
      setLoading(false)
    }
  }

  const renderList = (items = []) =>
    items.length ? (
      <ul className="pill-list">
        {items.map((item, idx) => (
          <li key={`${item}-${idx}`}>{item}</li>
        ))}
      </ul>
    ) : (
      <p className="muted">No entries provided.</p>
    )

  return (
    <div className="page">
      <header className="page-header">
        <div className="title-row">
          <div className="title">
            <div className="dot" />
            <h1>Medalytiq</h1>
          </div>
          <div className="header-actions">
            <button className="ghost small" onClick={handleReset}>New Patient 🔄</button>
            <span className="pill accent">Prototype · Not for clinical use</span>
          </div>
        </div>
        <p className="subtitle">
          AI-assisted clinical-style analysis for doctors. Upload labs, imaging, PDFs, or paste notes to
          generate a structured report with hypotheses and recommendations. Final decisions always belong to the
          clinician.
        </p>
      </header>

      <main className="grid">
        <section className="panel">
          <div
            className="dropzone"
            onDrop={handleDrop}
            onDragOver={preventDefault}
            onDragEnter={preventDefault}
          >
            <div className="dropzone-text">
              <p className="label">Drag & drop files here</p>
              <p className="muted">PDFs, images (JPG/PNG), or text files. Combine with free-text notes.</p>
            </div>
            <div className="actions">
              <button className="ghost" type="button" onClick={() => fileInputRef.current?.click()}>
                Browse files
              </button>
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".pdf,image/*,.txt"
                hidden
                onChange={(e) => handleFiles(e.target.files)}
              />
              <span className="muted">Files stay local; used only for this analysis.</span>
            </div>
          </div>

          {files.length > 0 && (
            <div className="file-list">
              <div className="file-list">
                {files.map((file) => (
                  <div className="file-item" key={`${file.name}-${file.lastModified}`}>
                    {file.preview ? (
                      <img src={file.preview} alt="preview" className="file-preview" />
                    ) : (
                      <div className="file-icon">📄</div>
                    )}
                    <span className="file-name">{file.name}</span>
                    <button type="button" className="remove-btn" onClick={() => removeFile(file)} aria-label={`Remove ${file.name}`}>
                      ×
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          <label className="field">
            <span>Optional clinical notes or extracted text</span>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste lab values, imaging impressions, symptoms, or clinician notes."
              rows={8}
            />
          </label>

          <div className="metadata">
            <label className="field">
              <span>Age</span>
              <input
                type="number"
                min="0"
                inputMode="numeric"
                value={age}
                onChange={(e) => setAge(e.target.value)}
                placeholder="e.g., 42"
              />
            </label>
            <label className="field">
              <span>Sex</span>
              <select value={sex} onChange={(e) => setSex(e.target.value)}>
                <option value="">Select</option>
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other / Intersex / Prefer not to say</option>
              </select>
            </label>
          </div>

          <div className="cta-row">
            <div>
              <p className="muted small">
                Output is for educational support only. It is not a diagnosis; clinicians decide final steps.
              </p>
              {error && <p className="error">{error}</p>}
            </div>
            <button className="primary" type="button" disabled={loading} onClick={handleAnalyze}>
              {loading ? 'Analyzing with RAG…' : 'Analyze Case'}
            </button>
          </div>
        </section>

        <section className="panel">
          <div className="panel-heading">
            <h2>Analysis</h2>
            <div className="panel-actions">
              {result && (
                <button className="ghost small" onClick={handleCopy}>Copy Report 📋</button>
              )}
            </div>
          </div>
          {!result && <p className="muted">Upload documents and click Analyze to see the report.</p>}

          {result && (
            <div className="report">
              <div className="summary-card">
                <h3>Summary</h3>
                <p>{result.report.summary}</p>
              </div>

              <div className="report-grid">
                <div>
                  <h4>Strengths</h4>
                  {renderList(result.report.strengths)}
                </div>
                <div>
                  <h4>Problems / Risks</h4>
                  {renderList(result.report.problems)}
                </div>
                <div>
                  <h4>Clinical Hypotheses</h4>
                  {renderList(result.report.hypotheses)}
                </div>
                <div>
                  <h4>Recommendations</h4>
                  {renderList(result.report.recommendations)}
                </div>
              </div>

              <div className="raw">
                <h4>Full Text</h4>
                <pre>{result.report.raw_report}</pre>
              </div>

              <div className="footnote">
                <p className="muted">
                  Disclaimer: {result.report.disclaimer} Data shown is generated from uploaded content and
                  clinician-provided notes. Always verify against source documents and reference ranges.
                </p>
                <p className="muted">
                  Extracted text (for debugging):{' '}
                  <span className="mono">{result.extracted_text || 'n/a'}</span>
                </p>
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}

export default App
