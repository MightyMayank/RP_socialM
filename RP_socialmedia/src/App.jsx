import SocialScheduler from './components/SocialScheduler'
import ConnectLinkedInButton from './components/ConnectLinkedInButton'

function App() {
  return (
    <div className="relative">
      <div className="flex items-center justify-between px-6 pt-6">
        <h2 className="text-sm font-semibold uppercase tracking-[0.35em] text-slate-500">
          Settings
        </h2>
        <ConnectLinkedInButton />
      </div>
      <SocialScheduler />
    </div>
  )
}

export default App
