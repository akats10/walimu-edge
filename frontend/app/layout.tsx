import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = {title:'Walimu Edge | STEM classroom',description:'Offline-first STEM learning'};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
