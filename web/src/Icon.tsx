const paths = {
  box: 'M12 2 2 7v10l10 5 10-5V7L12 2ZM2 7l10 5 10-5M12 12v10M7 4.5l10 5V14',
  QUEUED: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2',
  CLAIMED: 'M15 6a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM3 20v-2a5 5 0 0 1 5-5h5M14 17l2.5 2.5L22 14',
  DONE: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM8 12l3 3 5-6',
  NEEDS_SUPERVISOR: 'M10.3 4a2 2 0 0 1 3.4 0l8 14a2 2 0 0 1-1.7 3H4a2 2 0 0 1-1.7-3ZM12 9v4m0 3v.3',
  scan: 'M3 8V4h4m10 0h4v4M3 16v4h4m10 0h4v-4M7 9v6m3-6v6m4-6v6m3-6v6M2 12h20',
  plus: 'M12 5v14M5 12h14',
  sparkle: 'M10 4Q9 12 2 13q7 1 8 9 1-8 8-9-7-1-8-9ZM19 2v6m-3-3h6',
  board: 'M3 4h18v16H3ZM9 4v16m6-16v16',
  send: 'M3 4l18 8-18 8 3-8-3-8ZM6 12h15',
  pin: 'M19 10c0 5-7 12-7 12S5 15 5 10a7 7 0 1 1 14 0ZM14 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
  pulse: 'M2 12h5l3-8 4 16 3-8h5',
  filter: 'M3 7h5m4 0h9M3 17h9m4 0h5M8 5h4v4H8Zm4 10h4v4h-4Z',
};

export default function Icon({ name }: { name: keyof typeof paths }) {
  return <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    <path d={paths[name]} />
  </svg>;
}
