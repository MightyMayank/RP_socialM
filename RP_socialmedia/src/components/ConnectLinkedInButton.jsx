import { useCallback, useEffect, useState } from 'react'

const LI_BLUE = '#0A66C2'

function ConnectLinkedInButton() {
  const [toast, setToast] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    if (params.get('linkedin') === 'connected') {
      setToast({ type: 'success', message: 'LinkedIn account connected successfully!' })
      window.history.replaceState({}, '', window.location.pathname)
    } else if (params.get('linkedin') === 'error') {
      const detail = params.get('detail') || 'Authorization failed'
      setToast({ type: 'error', message: `LinkedIn connection failed: ${detail}` })
      window.history.replaceState({}, '', window.location.pathname)
    }
  }, [])

  useEffect(() => {
    if (toast) {
      const timer = setTimeout(() => setToast(null), 5000)
      return () => clearTimeout(timer)
    }
  }, [toast])

  const handleConnect = useCallback(async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/linkedin/oauth/initiate/')
      if (!res.ok) {
        setToast({ type: 'error', message: 'Failed to start LinkedIn authorization' })
        return
      }
      const data = await res.json()
      window.location.href = data.auth_url
    } catch {
      setToast({ type: 'error', message: 'Network error — is the backend running?' })
    } finally {
      setLoading(false)
    }
  }, [])

  return (
    <>
      <button
        type="button"
        onClick={handleConnect}
        disabled={loading}
        className="inline-flex items-center gap-2 rounded-full px-6 py-3 text-sm font-semibold text-white transition-all hover:brightness-110 disabled:opacity-60"
        style={{ backgroundColor: LI_BLUE }}
      >
        {loading ? (
          <>
            <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
            </svg>
            Connecting...
          </>
        ) : (
          <>
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="currentColor">
              <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
            </svg>
            Connect LinkedIn
          </>
        )}
      </button>

      {toast && (
        <div
          className={`fixed bottom-6 right-6 z-50 flex items-center gap-3 rounded-2xl px-5 py-4 text-sm font-medium shadow-2xl backdrop-blur-xl transition-all ${
            toast.type === 'success'
              ? 'border border-emerald-400/30 bg-emerald-900/60 text-emerald-100'
              : 'border border-red-400/30 bg-red-900/60 text-red-100'
          }`}
        >
          {toast.type === 'success' ? (
            <svg className="h-5 w-5 shrink-0 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          ) : (
            <svg className="h-5 w-5 shrink-0 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          )}
          {toast.message}
        </div>
      )}
    </>
  )
}

export default ConnectLinkedInButton
