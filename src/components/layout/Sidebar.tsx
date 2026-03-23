import { cn } from '@/utils/cn'

export type ViewName = 'terminal' | 'markets' | 'portfolio' | 'activity' | 'settings'

interface SidebarProps {
  activeView: ViewName
  onViewChange: (view: ViewName) => void
}

interface NavItem {
  view: ViewName
  icon: string
  label: string
}

const NAV_ITEMS: NavItem[] = [
  { view: 'terminal',  icon: '[T]', label: 'TERMINAL'  },
  { view: 'markets',   icon: '[M]', label: 'MARKETS'   },
  { view: 'portfolio', icon: '[$]', label: 'PORTFOLIO' },
  { view: 'activity',  icon: '[≡]', label: 'ACTIVITY'  },
  { view: 'settings',  icon: '[⚙]', label: 'SETTINGS'  },
]

export function Sidebar({ activeView, onViewChange }: SidebarProps) {
  return (
    <aside className="fixed left-0 top-0 h-full w-16 bg-matrix-bg border-r border-matrix-border-primary z-20 flex flex-col items-center py-4 gap-2">
      {NAV_ITEMS.map(({ view, icon, label }) => {
        const isActive = activeView === view
        return (
          <button
            key={view}
            onClick={() => onViewChange(view)}
            title={label}
            className={cn(
              'w-full flex items-center justify-center h-12 font-mono text-sm transition-colors duration-150',
              isActive
                ? 'text-matrix-primary border-l-2 border-matrix-primary'
                : 'text-matrix-muted hover:text-matrix-primary border-l-2 border-transparent',
            )}
            aria-current={isActive ? 'page' : undefined}
          >
            {icon}
          </button>
        )
      })}
    </aside>
  )
}
