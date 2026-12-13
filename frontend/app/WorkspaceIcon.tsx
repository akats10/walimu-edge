import type { SVGProps } from 'react';
export type IconName = 'chat'|'book'|'lab'|'panel'|'plus'|'arrow'|'send'|'physics'|'math'|'language'|'refresh'|'check'|'search'|'copy'|'cpu'|'chevron';
const paths: Record<IconName,string> = {
 chat:'M20 11.5a7.5 7.5 0 0 1-7.5 7.5H4l1.7-4.1A7.5 7.5 0 1 1 20 11.5Z',
 book:'M12 6C9 4 6 4 3 5v14c3-1 6-1 9 1 3-2 6-2 9-1V5c-3-1-6-1-9 1Zm0 0v14',
 lab:'M9 3h6m-5 0v7l-5.4 8a2 2 0 0 0 1.7 3h11.4a2 2 0 0 0 1.7-3L14 10V3M8 15h8',
 panel:'M3 5h18v14H3zM9 5v14', plus:'M12 5v14M5 12h14', arrow:'M5 12h14m-6-6 6 6-6 6', send:'M12 19V5m-6 6 6-6 6 6',
 physics:'M4 17 20 7M4 7l16 10M12 3v18M12 12h.01', math:'M19 4H5l7 8-7 8h14',
 language:'M3 5h12M9 3v2m-4 0c0 5 4 9 8 11M13 5c0 5-4 9-8 11m9 5 4-10 4 10m-6.5-4h5',
 refresh:'M20 8a8 8 0 0 0-14-2L3 9m0-5v5h5m-4 7a8 8 0 0 0 14 2l3-3m0 5v-5h-5',
 check:'m5 12 4 4L19 6',search:'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13ZM16 16l5 5',copy:'M8 8h12v12H8zM16 8V4H4v12h4',cpu:'M6 6h12v12H6zM9 9h6v6H9zM9 3v3m6-3v3m-6 12v3m6-3v3M3 9h3m-3 6h3m12-6h3m-3 6h3',chevron:'m8 10 4 4 4-4'
};
export default function Icon({name,...props}:SVGProps<SVGSVGElement>&{name:IconName}){
 return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" width="20" height="20" aria-hidden="true" {...props}><path d={paths[name]}/></svg>;
}
