import type { CSSProperties } from 'react';

// A Material Design Icons name, the same names the mobile client draws (public/mdi, "npm run icons").
// Decorative: the text next to it names the thing.
export function Icon({ name, size = 20 }: { name: string; size?: number }) {
  const safe = /^[a-z0-9-]+$/.test(name) ? name : 'help-circle-outline';
  const style = {
    '--icon': `url(/mdi/${safe}.svg)`,
    width: size,
    height: size,
  } as CSSProperties;
  return <span className="mdi" style={style} aria-hidden="true" />;
}
