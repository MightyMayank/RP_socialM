# Frontend Structure

## Directory Layout

```
RP_socialmedia/
├── index.html                         # Vite HTML entry point
├── package.json                       # Dependencies and scripts
├── vite.config.js                     # Vite configuration
├── public/
│   ├── favicon.svg
│   └── icons.svg
├── src/
│   ├── main.jsx                       # React entry point
│   ├── App.jsx                        # Root component
│   ├── App.css                        # Global styles
│   ├── index.css                      # Tailwind imports
│   ├── assets/
│   │   ├── hero.png
│   │   ├── vite.svg
│   │   └── react.svg
│   └── components/
│       └── SocialScheduler.jsx        # Main scheduler component
└── dist/                              # Build output (gitignored)
```

---

## Entry Points

### `index.html`

This is the HTML shell that Vite uses as its entry point. It contains a single `<div id="root"></div>` where React mounts. Vite automatically injects the `<script>` tag for your compiled JavaScript.

### `src/main.jsx`

```jsx
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
```

This is the **React entry point**. It:
1. Imports `index.css` (Tailwind styles).
2. Creates a React root on the `#root` div.
3. Renders the `<App />` component.

---

## Component Tree

```mermaid
graph TD
    main[main.jsx] --> App[App.jsx]
    App --> SS[SocialScheduler]
    SS --> UP[Upload Media Section]
    SS --> CP[Choose Platforms Section]
    SS --> CC[Per-Platform Captions]
    SS --> Status[Status Bar]
    SS --> Actions[Share / Discard Buttons]
```

---

## Components

### `App.jsx` — Root Component

**Purpose:** The top-level component. Currently just renders `SocialScheduler`.

As the project grows, `App.jsx` will handle:
- **Routing** (via React Router) — pages like Dashboard, Login, Settings.
- **Auth state** — checking if the user is logged in via LinkedIn.
- **Layout** — sidebar, header, main content area.

### `SocialScheduler.jsx` — Main Feature Component

**Purpose:** Allows users to create a multi-platform post — upload media, select target platforms, write per-platform captions, and share.

**State managed:**

```javascript
const [activePlatforms, setActivePlatforms] = useState([])  // Selected platform IDs
const [captions, setCaptions] = useState({})                 // { platformId: "caption text" }
const [files, setFiles] = useState([])                        // Uploaded files
const [status, setStatus] = useState('')                      // Status messages
```

**Key functions:**

| Function | Purpose |
|---|---|
| `togglePlatform(id)` | Adds/removes a platform from `activePlatforms` |
| `handleFileChange(event)` | Stores selected files in state, updates status text |
| `handleCaptionChange(platformId, value)` | Updates caption for a specific platform |
| `handleShare()` | Validates, shows status (future: calls API) |
| `handleDiscard()` | Resets all state to initial values |

**Platforms defined:**

```javascript
const platforms = [
  { id: 'instagram', label: 'Instagram', accent: 'from-pink-500 to-orange-400' },
  { id: 'telegram',  label: 'Telegram',  accent: 'from-sky-500 to-cyan-400' },
  { id: 'facebook',  label: 'Facebook',  accent: 'from-blue-600 to-indigo-500' },
  { id: 'twitter',   label: 'X / Twitter', accent: 'from-slate-700 to-slate-500' },
  { id: 'linkedin',  label: 'LinkedIn',  accent: 'from-blue-700 to-sky-500' },
]
```

Each platform has a `gradient accent` class used for the active button styling.

**UI Sections:**

1. **Header** — App title + active platform counter.
2. **Upload Media** — Drag-and-drop file input (images/video). Shows file names when selected.
3. **Choose Platforms** — Toggle buttons for each platform. When active, caption textareas appear.
4. **Per-Platform Captions** — One textarea per selected platform. Each platform gets its own caption.
5. **Status Bar** — Shows validation messages, upload status, and queuing confirmation.
6. **Discard / Share Buttons** — Reset or submit.

---

## Styling

Uses **Tailwind CSS v4** with the **Vite plugin** (`@tailwindcss/vite`).

### `vite.config.js`

```javascript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
})
```

Tailwind is included as a Vite plugin (not a PostCSS plugin like in v3).

### `src/index.css`

Contains the `@import "tailwindcss"` directive. This is how Tailwind v4 is activated.

### Design choices:

- **Dark theme** — `bg-slate-950` background, `text-slate-100` text ensures a dark-first UI.
- **Glass morphism** — `backdrop-blur-xl` on the main card, translucent borders (`border-white/10`), semi-transparent backgrounds (`bg-white/10`).
- **Gradient accents** — Each platform button uses a unique gradient when active.
- **Consistent radius** — `rounded-2xl` on cards, `rounded-xl` on inputs, `rounded-full` on platform pills.
- **Responsive** — Uses `sm:` and `lg:` breakpoints for padding/layout adjustments.

---

## Build & Development

### Commands

| Command | Purpose |
|---|---|
| `npm run dev` | Start Vite dev server on `localhost:5173` |
| `npm run build` | Production build → outputs to `dist/` |
| `npm run preview` | Preview the production build locally |
| `npm run lint` | Run oxlint (linter) |

### Hot Module Replacement (HMR)

Vite enables HMR by default — when you edit a component, the browser updates instantly without a full page reload.

---

## Future Enhancements

- **React Router** for multi-page navigation (Login, Dashboard, Settings).
- **API client module** (`src/api/`) to centralize HTTP calls to Django.
- **State management** (Context API or Zustand) for global auth state.
- **Testing** with Vitest + React Testing Library.
