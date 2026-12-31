/** One-colour line icons, drawn on a 24 x 24 grid. */
const PATHS = {
  menu: "M4 6h16M4 12h16M4 18h16",
  "data-quality": "M5 5c0-1.500 3-2.500 7-2.500s7 1 7 2.500-3 2.500-7 2.500-7-1-7-2.500zM5 5v14c0 1.500 3 2.500 7 2.500s7-1 7-2.500V5M5 12c0 1.500 3 2.500 7 2.500s7-1 7-2.500",
  experiments: "M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3M8 15h8",
  activity: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l4 2",
  campaign: "M5 21V4M5 4h12l-2.500 4L17 12H5",
  overview: "M4 4h7v7H4zM13 4h7v4h-7zM13 11h7v9h-7zM4 14h7v6H4z",
  products: "M12 3l8 3v6c0 4.500-3.500 7.500-8 9-4.500-1.500-8-4.500-8-9V6z",
  channels: "M4 10v4h3l9 5V5l-9 5zM19 9v6",
  roi: "M4 20V4M4 20h16M7 15l4-4 3 3 6-7",
  competitors: "M4 21V8l7-4v17M11 10h9v11H4M7 9v.01M7 13v.01M7 17v.01M15 14v.01M15 17v.01",
  external: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18-3-3-3-15 0-18",
  trends: "M3 17l6-6 4 4 8-8M15 7h6v6",
  retention: "M9 11a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7zM3 20c0-3.500 2.500-6 6-6s6 2.500 6 6M16 4.500a3.500 3.500 0 0 1 0 6.500M17 14c2.500.500 4 3 4 6",
  budget: "M4 7h10M18 7h2M4 17h4M12 17h8M16 4v6M10 14v6",
  recommendations: "M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.500c1 1 1 2 1 2.500h6c0-.500 0-1.500 1-2.500A6 6 0 0 0 12 3z",
  validation: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM8 12l3 3 5-6",
  settings: "M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM12 3v3M12 18v3M3 12h3M18 12h3M5.600 5.600l2.100 2.100M16.300 16.300l2.100 2.100M18.400 5.600l-2.100 2.100M7.700 16.300l-2.100 2.100",
  sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.500 1.500M17.500 17.500L19 19M19 5l-1.500 1.500M6.500 17.500L5 19",
  moon: "M20 14.500A8.500 8.500 0 0 1 9.500 4 8.500 8.500 0 1 0 20 14.500z",
  info: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v6M12 7.500v.01",
};

export default function Icon({ name, size = 18 }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.800" strokeLinecap="round" strokeLinejoin="round">
      <path d={PATHS[name]} />
    </svg>
  );
}
