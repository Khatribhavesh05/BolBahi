import { useSession } from './useSession.js'

// The call status, with "off" split into never started (idle) and ended (stopped).
export default function useTalkState() {
  const { status, started } = useSession()
  if (status === 'error') return 'stopped'
  if (status === 'idle') return started ? 'stopped' : 'idle'
  return status
}
