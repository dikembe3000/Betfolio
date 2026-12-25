import type { ReactNode } from 'react';

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body style={{ margin: 0, fontFamily: 'Inter, ui-sans-serif, system-ui', background: '#f5f7fa', color: '#16202c' }}>{children}</body></html>;
}
