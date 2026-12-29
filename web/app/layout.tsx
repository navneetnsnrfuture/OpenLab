import type {Metadata} from "next"; import "./globals.css";
export const metadata:Metadata={title:"OpenLab • Local cloud cost workspace",icons:{icon:"/openlab-logo.webp"},description:"One Platform. Every Cloud. Endless Possibilities. Open-source by NSNR_LAB."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
