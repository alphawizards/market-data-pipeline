import { useState, useRef, useEffect } from 'react'
import { MatrixCard } from '@/components/ui/Card'
import { MatrixInput } from '@/components/ui/Input'
import { MatrixButton } from '@/components/ui/Button'

interface SettingsViewProps {
  openRouterKey?: string
  onSaveApiKey?: (key: string) => void
}

interface ParamRowProps {
  label: string
  value: string
}

function ParamRow({ label, value }: ParamRowProps) {
  return (
    <p className="text-matrix-primary text-xs font-mono">
      [<span className="text-matrix-muted">{label}</span>: {value}]
    </p>
  )
}

export function SettingsView({ openRouterKey = '', onSaveApiKey }: SettingsViewProps) {
  const [apiKey, setApiKey]     = useState(openRouterKey)
  const [showKey, setShowKey]   = useState(false)
  const [saved, setSaved]       = useState(false)
  const saveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    return () => {
      if (saveTimerRef.current) clearTimeout(saveTimerRef.current)
    }
  }, [])

  function handleSave() {
    onSaveApiKey?.(apiKey)
    if (saveTimerRef.current) clearTimeout(saveTimerRef.current)
    setSaved(true)
    saveTimerRef.current = setTimeout(() => setSaved(false), 2000)
  }

  return (
    <div className="flex flex-col gap-6 p-4 max-w-2xl">
      {/* API Keys section */}
      <MatrixCard title="API KEYS">
        <div className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <div className="flex items-end gap-2">
              <MatrixInput
                label="OPENROUTER API KEY"
                type={showKey ? 'text' : 'password'}
                value={apiKey}
                onChange={(e) => {
                  setApiKey(e.target.value)
                  setSaved(false)
                }}
                placeholder="sk-or-..."
                className="flex-1"
              />
              <MatrixButton
                variant="secondary"
                size="sm"
                onClick={() => setShowKey((v) => !v)}
              >
                {showKey ? 'HIDE' : 'SHOW'}
              </MatrixButton>
            </div>

            <MatrixButton
              variant="primary"
              size="sm"
              onClick={handleSave}
              disabled={!apiKey.trim()}
              className="self-start"
            >
              {saved ? '[SAVED ✓]' : 'SAVE KEY'}
            </MatrixButton>
          </div>
        </div>
      </MatrixCard>

      {/* Risk Parameters section */}
      <MatrixCard title="RISK PARAMETERS">
        <div className="flex flex-col gap-2 mb-3">
          <ParamRow label="BET SIZE"             value="5%" />
          <ParamRow label="MAX POSITIONS"        value="5" />
          <ParamRow label="MAX DAILY LOSS"       value="10%" />
          <ParamRow label="EMERGENCY STOP DD"    value="20%" />
          <ParamRow label="STOP LOSS"            value="15%" />
          <ParamRow label="TAKE PROFIT"          value="30%" />
          <ParamRow label="ODDS MOVEMENT THRESH" value="5%" />
          <ParamRow label="MAX HOLD HOURS"       value="48" />
        </div>
        <p className="text-matrix-muted text-xs font-mono">
          [NOTE: RISK PARAMS ARE CONFIGURED IN .ENV / SERVICES — NOT EDITABLE HERE]
        </p>
      </MatrixCard>
    </div>
  )
}
