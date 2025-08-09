import React from 'react'

const paths = {
  trigger: (<path d="M4 3v10l9-5-9-5z"/>),
  requirement: (<>
    <rect x="3" y="2" width="10" height="12" rx="2"/>
    <path d="M5 6h6M5 9h6"/>
  </>),
  hld: (<>
    <rect x="2.5" y="2.5" width="4" height="4" rx="1"/>
    <rect x="9.5" y="2.5" width="4" height="4" rx="1"/>
    <rect x="6" y="9.5" width="4" height="4" rx="1"/>
    <path d="M6.5 6.5l1 2M11.5 6.5l-1 2"/>
  </>),
  lld: (<>
    <path d="M3 4h10M3 8h10M3 12h10"/>
  </>),
  coding: (<path d="M6 12l-3-3 3-3M10 6l3 3-3 3"/>),
  junit: (<>
    <path d="M4 12c0-3 8-3 8 0v1H4z"/>
    <path d="M6 9V5a2 2 0 114 0v4"/>
  </>),
  qa: (<>
    <circle cx="7" cy="7" r="4"/>
    <path d="M10 10l3 3"/>
  </>),
  review: (<>
    <circle cx="7" cy="7" r="4"/>
    <path d="M10.5 10.5l3 3"/>
  </>),
  branching: (<path d="M5 4v8M11 4v4a3 3 0 01-3 3H5"/>),
  condition: (<>
    <path d="M3 8h10"/>
    <circle cx="6" cy="8" r="2"/>
    <rect x="9" y="6" width="4" height="4" rx="1"/>
  </>),
  http: (<>
    <circle cx="8" cy="8" r="5"/>
    <path d="M3 8h10M8 3a12 12 0 010 10M8 3a12 12 0 000 10"/>
  </>),
  tool: (<>
    <path d="M3 10l4 4 6-6-1.5-1.5"/>
    <path d="M12 4l2 2"/>
  </>),
  mcp_write: (<>
    <rect x="3" y="4" width="10" height="8" rx="2"/>
    <path d="M5 8h6M5 10h4"/>
  </>),
  mcp_read: (<>
    <rect x="3" y="4" width="10" height="8" rx="2"/>
    <path d="M5 8h6"/>
  </>),
  vector_upsert: (<>
    <circle cx="6" cy="6" r="2"/>
    <path d="M10 6h4M12 4v4"/>
  </>),
  vector_query: (<>
    <circle cx="7" cy="7" r="3.5"/>
    <path d="M10 10l3 3"/>
  </>),
  acp_send: (<path d="M3 8l10-5-4 5 4 5-10-5z"/>),
  acp_recv: (<path d="M13 8L3 3l4 5-4 5 10-5z"/>)
}

export default function Icon({ name = 'tool', size = 16, className }) {
  const content = paths[name] || paths.tool
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      {content}
    </svg>
  )
}
