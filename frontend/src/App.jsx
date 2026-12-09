import { useEffect, useState } from 'react'
import { Calculator, Clock, History, Info, MessageSquare, Send } from 'lucide-react'

const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')

function toolIcon(tool) {
  if (tool === 'calculator') return <Calculator size={16} />
  if (tool === 'get_time') return <Clock size={16} />
  return <MessageSquare size={16} />
}

export default function App() {
  const [prompt, setPrompt] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [error, setError] = useState('')
  const [showHistory, setShowHistory] = useState(true)
  const [showAbout, setShowAbout] = useState(false)

  async function loadHistory() {
    try {
      const response = await fetch(`${API_URL}/api/history`)
      if (!response.ok) throw new Error('History request failed')
      setHistory(await response.json())
    } catch {
      setError(`Could not connect to the API at ${API_URL}. Start the backend and retry.`)
    }
  }

  useEffect(() => {
    loadHistory()
  }, [])

  async function runAgent(event) {
    event.preventDefault()
    if (!prompt.trim()) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const response = await fetch(`${API_URL}/api/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Request failed')
      setResult(data)
      setPrompt('')
      await loadHistory()
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }

  async function openRun(id) {
    try {
      const response = await fetch(`${API_URL}/api/runs/${id}`)
      if (!response.ok) throw new Error('Run not found')
      setResult(await response.json())
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  return (
    <div className="app">
      <header>
        <div>
          <h1>Agent Tool Runner</h1>
          <p>AI-powered agent with tools</p>
        </div>
        <div className="header-actions">
          <button type="button" onClick={() => setShowAbout(true)}><Info size={16} /> About</button>
          <button type="button" onClick={() => setShowHistory((value) => !value)}><History size={16} /> {showHistory ? 'Hide' : 'Show'} History</button>
        </div>
      </header>

      {showAbout && (
        <div className="modal-backdrop" onClick={() => setShowAbout(false)}>
          <div className="modal" onClick={(event) => event.stopPropagation()}>
            <button className="modal-close" type="button" onClick={() => setShowAbout(false)}>x</button>
            <h2>About Agent Tool Runner</h2>
            <p>A React and FastAPI agent that interprets prompts, chooses a tool, executes it, and saves an execution trace.</p>
            <ul>
              <li>Calculator with safe AST evaluation</li>
              <li>Current date and time</li>
              <li>Echo responses</li>
              <li>Optional Groq AI intent selection</li>
              <li>SQLite or PostgreSQL run history</li>
            </ul>
          </div>
        </div>
      )}

      <main>
        {showHistory && (
          <aside>
            <h2><History size={18} /> Recent Runs</h2>
            {history.length === 0 ? (
              <p className="muted">No runs yet. Try the agent.</p>
            ) : (
              <div className="history-list">
                {history.map((run) => (
                  <button type="button" className="history-item" key={run.id} onClick={() => openRun(run.id)}>
                    <strong>{run.prompt}</strong>
                    <span>{toolIcon(run.tool_used)} {run.tool_used}</span>
                    <small>{new Date(run.created_at).toLocaleString()}</small>
                  </button>
                ))}
              </div>
            )}
          </aside>
        )}

        <section>
          <form onSubmit={runAgent}>
            <textarea
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              placeholder="Examples:&#10;What is 15 percent of 200?&#10;Add 5 and 7 then multiply by 2"
              rows="3"
            />
            <button className="run-button" type="submit" disabled={loading || !prompt.trim()}>
              {loading ? 'Thinking...' : <><Send size={16} /> Run Agent</>}
            </button>
          </form>

          <div className="suggestions">
            {["What's 15 percent of 200?", 'Add 5 and 7 then multiply by 2', 'What time is it?', 'Say hello'].map((suggestion) => (
              <button type="button" key={suggestion} onClick={() => setPrompt(suggestion)}>{suggestion}</button>
            ))}
          </div>

          {error && <div className="error">{error}</div>}

          {result ? (
            <div className="result">
              <div className="result-heading">
                <h2>Result</h2>
                {result.ai_mode && <span className="ai-badge">AI Mode</span>}
              </div>
              <div className="answer">
                <small>Final Answer</small>
                <strong>{result.final_response}</strong>
              </div>
              <div className="tool-used">Tool used: <span>{toolIcon(result.tool_used)} {result.tool_used}</span></div>
              {result.trace && (
                <div className="trace">
                  <h3>Execution Trace</h3>
                  {result.trace.map((step, index) => (
                    <div className="trace-step" key={index}>
                      <b>Step {step.step}: {step.action}</b>
                      {step.tool_chosen && <p>Tool: {step.tool_chosen}</p>}
                      {step.arguments && <p>Arguments: {step.arguments}</p>}
                      {step.raw_result && <p>Raw result: {step.raw_result}</p>}
                      {step.success !== undefined && <p className={step.success ? 'success' : 'failure'}>{step.success ? 'Success' : 'Failed'}</p>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            !loading && (
              <div className="welcome">
                <MessageSquare size={32} />
                <h2>Welcome to Agent Tool Runner</h2>
                <p>Type a prompt above to see the agent in action.</p>
              </div>
            )
          )}
        </section>
      </main>
    </div>
  )
}

