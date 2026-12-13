export type LabId = 'density' | 'particles' | 'reflection' | 'functions';
export type Phase = 'solid' | 'liquid' | 'gas';
export function buoyancy(mass:number, volume:number, fluidDensity:number): {density:number;state:'float'|'neutral'|'sink';submerged:number};
export function reflection(angle:number,length?:number): {reflectedAngle:number;dx:number;dy:number};
export function lineValue(m:number,c:number,x:number):number;
export function xIntercept(m:number,c:number):number|null;
export function particlePosition(i:number,phase:Phase,intensity:number,seconds:number):{x:number;y:number};
export function labForTopic(id:string):LabId|null;
