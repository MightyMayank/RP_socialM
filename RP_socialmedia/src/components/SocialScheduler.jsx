import { useState } from 'react'

function getCookie(name) {
  const value = `; ${document.cookie}`
  const parts = value.split(`; ${name}=`)
  if (parts.length === 2) return parts.pop().split(';').shift()
  return ''
}

const platforms = [
  { id: 'instagram', label: 'Instagram', accent: 'from-pink-500 to-orange-400' },
  { id: 'telegram', label: 'Telegram', accent: 'from-sky-500 to-cyan-400' },
  { id: 'facebook', label: 'Facebook', accent: 'from-blue-600 to-indigo-500' },
  { id: 'twitter', label: 'X / Twitter', accent: 'from-slate-700 to-slate-500' },
  { id: 'linkedin', label: 'LinkedIn', accent: 'from-blue-700 to-sky-500' },
]

function SocialScheduler() {
  const [activePlatforms, setActivePlatforms] = useState([])
  const [captions, setCaptions] = useState({})
  const [files, setFiles] = useState([])
  const [status, setStatus] = useState('')

  const togglePlatform = (platformId) => {
    setActivePlatforms((current) =>
      current.includes(platformId)
        ? current.filter((item) => item !== platformId)
        : [...current, platformId],
    )
    setStatus('')
  }

  const handleFileChange = (event) => {
    const selectedFiles = Array.from(event.target.files || [])
    setFiles(selectedFiles)
    setStatus(
      selectedFiles.length > 0
        ? `${selectedFiles.length} media file${selectedFiles.length > 1 ? 's' : ''} selected`
        : 'No files selected',
    )
  }

  const handleCaptionChange = (platformId, value) => {
    setCaptions((current) => ({ ...current, [platformId]: value }))
  }

  const handleShare = async () => {
    if (activePlatforms.length === 0) {
      setStatus('Choose at least one platform to share your post.')
      return
    }

    const selectedLabels = activePlatforms
      .map((platformId) => platforms.find((item) => item.id === platformId)?.label)
      .filter(Boolean)

    const linkedinSelected = activePlatforms.includes('linkedin')

    if (!linkedinSelected) {
      setStatus(`Only LinkedIn publishing is available right now. Deselect other platforms and try again.`)
      return
    }

    if (activePlatforms.length > 1) {
      setStatus('Only LinkedIn publishing is implemented so far. Please select only LinkedIn.')
      return
    }

    setStatus('Publishing to LinkedIn...')

    try {
      const caption = captions['linkedin'] || ''
      if (!caption.trim()) {
        setStatus('Please write a caption for LinkedIn.')
        return
      }

      const csrfToken = getCookie('csrftoken')

      let mediaIds = []
      if (files.length > 0) {
        for (const file of files) {
          const formData = new FormData()
          formData.append('file', file)
          const uploadRes = await fetch('/api/linkedin/media/upload/', {
            method: 'POST',
            credentials: 'include',
            headers: { 'X-CSRFToken': csrfToken },
            body: formData,
          })
          if (uploadRes.ok) {
            const uploadData = await uploadRes.json()
            mediaIds.push(uploadData.media_id)
          }
        }
      }

      const res = await fetch('/api/linkedin/posts/', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
        body: JSON.stringify({ caption, media_ids: mediaIds }),
      })

      if (!res.ok) {
        const err = await res.json()
        setStatus(`Error: ${err.detail || 'Failed to create post'}`)
        return
      }

      const data = await res.json()
      setStatus(`Post queued! ID: ${data.post_id}`)
    } catch {
      setStatus('Network error — is the backend running?')
    }
  }

  const handleDiscard = () => {
    setActivePlatforms([])
    setCaptions({})
    setFiles([])
    setStatus('Draft discarded.')
  }

  return (
    <div className="min-h-screen bg-slate-950 px-4 py-10 text-slate-100 sm:px-6 lg:px-8">
      <div className="mx-auto flex max-w-4xl flex-col rounded-3xl border border-white/10 bg-white/10 p-6 shadow-2xl shadow-black/30 backdrop-blur-xl sm:p-8">
        <div className="mb-8 flex items-center justify-between gap-4">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.35em] text-cyan-300">
              Social Studio
            </p>
            <h1 className="mt-2 text-3xl font-semibold sm:text-4xl">
              Multi-platform scheduler
            </h1>
          </div>
          <div className="rounded-full border border-cyan-400/30 bg-cyan-400/10 px-4 py-2 text-sm text-cyan-200">
            {activePlatforms.length} active
          </div>
        </div>

        <section className="rounded-2xl border border-white/10 bg-slate-900/70 p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-medium">Upload media</h2>
            <span className="text-sm text-slate-400">Images or video</span>
          </div>

          <label className="group flex cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed border-cyan-400/40 bg-slate-800/70 px-6 py-10 text-center transition hover:border-cyan-300 hover:bg-slate-800">
            <span className="mb-3 text-4xl">📤</span>
            <span className="text-base font-medium text-white">
              Drop files here or click to browse
            </span>
            <span className="mt-2 text-sm text-slate-400">
              PNG, JPG, MP4, GIF and more
            </span>
            <input
              type="file"
              accept="image/*,video/*"
              multiple
              className="sr-only"
              onChange={handleFileChange}
            />
          </label>

          {files.length > 0 && (
            <div className="mt-4 space-y-2">
              {files.map((file) => (
                <div
                  key={file.name}
                  className="rounded-xl border border-white/10 bg-slate-800/80 px-3 py-2 text-sm text-slate-300"
                >
                  {file.name}
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="mt-6 rounded-2xl border border-white/10 bg-slate-900/70 p-5">
          <h2 className="mb-4 text-lg font-medium">Choose platforms</h2>
          <div className="flex flex-wrap gap-3">
            {platforms.map((platform) => {
              const isActive = activePlatforms.includes(platform.id)
              return (
                <button
                  key={platform.id}
                  type="button"
                  onClick={() => togglePlatform(platform.id)}
                  className={`rounded-full border px-4 py-2 text-sm font-medium transition ${
                    isActive
                      ? `border-transparent bg-gradient-to-r ${platform.accent} text-white shadow-lg shadow-cyan-500/20`
                      : 'border-white/10 bg-slate-800/80 text-slate-300 hover:border-cyan-400/40 hover:text-white'
                  }`}
                >
                  {platform.label}
                </button>
              )
            })}
          </div>

          <div className="mt-5 space-y-3">
            {activePlatforms.map((platformId) => {
              const platform = platforms.find((item) => item.id === platformId)
              return (
                <div
                  key={platformId}
                  className="rounded-2xl border border-white/10 bg-slate-800/60 p-4"
                >
                  <div className="mb-3 flex items-center justify-between">
                    <h3 className="font-medium text-white">{platform?.label} caption</h3>
                    <span className="text-xs uppercase tracking-[0.25em] text-slate-400">
                      {platformId}
                    </span>
                  </div>
                  <textarea
                    value={captions[platformId] || ''}
                    onChange={(event) => handleCaptionChange(platformId, event.target.value)}
                    rows="4"
                    placeholder={`Write a ${platform?.label} caption...`}
                    className="w-full rounded-xl border border-white/10 bg-slate-900/80 px-4 py-3 text-sm text-slate-100 outline-none ring-0 placeholder:text-slate-500 focus:border-cyan-400"
                  />
                </div>
              )
            })}
          </div>
        </section>

        {status && (
          <div className="mt-5 rounded-xl border border-cyan-400/20 bg-cyan-400/10 px-4 py-3 text-sm text-cyan-100">
            {status}
          </div>
        )}

        <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={handleDiscard}
            className="rounded-2xl border border-white/10 bg-slate-800/80 px-5 py-3 font-medium text-slate-200 transition hover:bg-slate-700"
          >
            Discard
          </button>
          <button
            type="button"
            onClick={handleShare}
            className="rounded-2xl bg-gradient-to-r from-cyan-500 to-blue-600 px-5 py-3 font-semibold text-white shadow-lg shadow-cyan-500/20 transition hover:opacity-90"
          >
            Share Post
          </button>
        </div>
      </div>
    </div>
  )
}

export default SocialScheduler
