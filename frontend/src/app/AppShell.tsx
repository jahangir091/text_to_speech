import { Library, Mic, Users } from 'lucide-react'
import { NavLink, Outlet } from 'react-router'
import { ThemeProvider } from 'next-themes'
import { Toaster } from 'sonner'
import { StatusPill } from '@/components/StatusPill'
import { PlayerBar } from '@/components/PlayerBar'
import { cn } from '@/lib/utils'

const nav = [
  { to: '/', label: 'Studio', icon: Mic },
  { to: '/voices', label: 'Voices', icon: Users },
  { to: '/library', label: 'Library', icon: Library },
]

export function AppShell() {
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem>
      <div className="flex min-h-svh flex-col">
        <header className="border-b bg-card/80 backdrop-blur">
          <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
            <Brand />
            <nav className="hidden items-center gap-1 md:flex" aria-label="Main">
              {nav.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/'}
                  className={({ isActive }) =>
                    cn(
                      'inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors hover:bg-accent',
                      isActive && 'bg-accent text-accent-foreground',
                    )
                  }
                >
                  <Icon className="h-4 w-4" aria-hidden />
                  {label}
                </NavLink>
              ))}
            </nav>
            <StatusPill />
          </div>
        </header>
        <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col px-4 py-4 pb-24 md:pb-4">
          <Outlet />
        </main>
        <nav className="fixed bottom-14 left-0 right-0 z-40 flex border-t bg-card/95 backdrop-blur md:hidden" aria-label="Mobile">
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                cn('flex flex-1 flex-col items-center gap-1 py-2 text-xs', isActive ? 'text-primary' : 'text-muted-foreground')
              }
            >
              <Icon className="h-5 w-5" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="fixed bottom-0 left-0 right-0 z-50 md:static">
          <PlayerBar />
        </div>
        <Toaster richColors position="top-center" />
      </div>
    </ThemeProvider>
  )
}

function Brand() {
  return (
    <div className="flex items-center gap-2">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-sm font-bold text-primary-foreground">K</span>
      <span className="font-semibold">Kokoro Studio</span>
    </div>
  )
}