'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

interface SidebarSection {
  title: string
  items: { slug: string; title: string }[]
}

export default function DocsSidebarClient({ sidebar }: { sidebar: SidebarSection[] }) {
  const pathname = usePathname()

  return (
    <nav className="sticky top-20 max-h-[calc(100vh-5rem)] overflow-y-auto">
      {sidebar.map((section) => (
        <div key={section.title} className="mb-6">
          <h3 className="mb-2 text-sm font-semibold text-foreground">
            {section.title}
          </h3>
          <ul className="space-y-1">
            {section.items.map((item) => {
              const href = `/docs/${item.slug}`
              const isActive = pathname === href
              return (
                <li key={item.slug}>
                  <Link
                    href={href}
                    className={`block rounded px-2 py-1 text-sm transition-colors ${
                      isActive
                        ? 'bg-primary-lightest text-primary font-medium'
                        : 'text-neutral-100 hover:text-primary'
                    }`}
                  >
                    {item.title}
                  </Link>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </nav>
  )
}
