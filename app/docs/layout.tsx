import { getDocsSidebar } from '@/lib/content'
import DocsSidebarClient from './DocsSidebarClient'

export default function DocsLayout({
  children,
}: {
  children: React.ReactNode
}) {
  const sidebar = getDocsSidebar()

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex gap-8">
        <aside className="hidden w-56 shrink-0 md:block">
          <DocsSidebarClient sidebar={sidebar} />
        </aside>
        <main className="min-w-0 flex-1">
          <article className="prose prose-neutral max-w-none dark:prose-invert">
            {children}
          </article>
        </main>
      </div>
    </div>
  )
}
