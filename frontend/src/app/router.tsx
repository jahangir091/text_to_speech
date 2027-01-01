import { createBrowserRouter } from 'react-router'
import { AppShell } from '@/app/AppShell'
import { LibraryPage } from '@/features/library/LibraryPage'
import { StudioPage } from '@/features/studio/StudioPage'
import { VoicesPage } from '@/features/voices/VoicesPage'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppShell />,
    children: [
      { index: true, element: <StudioPage /> },
      { path: 'voices', element: <VoicesPage /> },
      { path: 'library', element: <LibraryPage /> },
    ],
  },
])