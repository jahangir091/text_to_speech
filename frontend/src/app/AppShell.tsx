import { Library, Mic, Users } from 'lucide-react'
import { NavLink, Outlet } from 'react-router'
import { ThemeProvider } from 'next-themes'
import { Toaster } from 'sonner'
import { StatusPill } from '@/components/StatusPill'
import { PlayerBar } from '@/components/PlayerBar'
import { ThemeToggle } from '@/components/ThemeToggle'
import { cn } from '@/lib/utils'

const nav = [
  { to: '/', label: 'Studio', icon: Mic },
  { to: '/voices', label: 'Voices', icon: Users },
  { to: '/library', label: 'Library', icon: Library },
]

export function AppShell() {
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[100] focus:rounded-lg focus:bg-card focus:px-4 focus:py-2 focus:shadow-lg"
      >
        Skip to main content
      </a>
      <div className="flex min-h-svh flex-col">
        <header className="sticky top-0 z-50 border-b border-border/80 bg-card/90 backdrop-blur-md">
          <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-4 px-4 sm:h-16 sm:px-6">
            <Brand />
            <nav className="hidden items-center gap-1 rounded-full bg-muted/80 p-1 md:flex" aria-label="Main">
              {nav.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/'}
                  className={({ isActive }) =>
                    cn(
                      'inline-flex cursor-pointer items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition-colors duration-200',
                      isActive
                        ? 'bg-card text-foreground shadow-sm'
                        : 'text-muted-foreground hover:text-foreground',
                    )
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden />
                  {label}
                </NavLink>
              ))}
            </nav>
            <div className="flex items-center gap-2">
              <StatusPill />
              <ThemeToggle />
            </div>
          </div>
        </header>
        <main
          id="main-content"
          className="mx-auto flex w-full max-w-7xl flex-1 flex-col px-4 py-6 pb-36 sm:px-6 md:pb-8"
        >
          <Outlet />
        </main>
        <nav
          className="fixed bottom-[4.75rem] left-0 right-0 z-40 flex border-t border-border bg-card/95 px-2 pb-[env(safe-area-inset-bottom)] backdrop-blur-md md:hidden"
          aria-label="Mobile"
        >
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                cn(
                  'flex min-h-11 flex-1 cursor-pointer flex-col items-center justify-center gap-0.5 py-2 text-[11px] font-medium transition-colors',
                  isActive ? 'text-primary' : 'text-muted-foreground',
                )
              }
            >
              <Icon className="h-5 w-5" aria-hidden />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="fixed bottom-0 left-0 right-0 z-50 pb-[env(safe-area-inset-bottom)] md:static md:pb-0">
          <PlayerBar />
        </div>
        <Toaster richColors position="top-center" closeButton />
      </div>
    </ThemeProvider>
  )
}

function Brand() {
  return (
    <div className="flex items-center gap-3">
      <span
        className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-sm font-bold text-primary-foreground shadow-sm"
        aria-hidden
      >
        K
      </span>
      <div className="leading-tight">
        <span className="block text-sm font-semibold tracking-tight">Kokoro Studio</span>
        <span className="hidden text-xs text-muted-foreground sm:block">Text to speech</span>
      </div>
    </div>
  )
}