import Link from 'next/link'
import { getAllDocs } from '@/lib/content'
import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: '技术文档',
  description: '技术学习笔记与文档',
}

export default function DocsPage() {
  const docs = getAllDocs()

  return (
    <div className="mx-auto max-w-4xl px-4 py-16">
      <h1 className="mb-8 text-3xl font-bold">技术文档</h1>
      <div className="grid gap-4">
        {docs.map((doc) => (
          <Link
            key={doc.slug}
            href={`/docs/${doc.slug}`}
            className="block rounded-lg border border-neutral-200 p-4 transition-all hover:border-primary hover:shadow-sm"
          >
            <h2 className="mb-1 font-semibold">{doc.frontmatter.title || doc.slug}</h2>
            {doc.frontmatter.description && (
              <p className="text-sm text-neutral-100">{doc.frontmatter.description}</p>
            )}
          </Link>
        ))}
      </div>
    </div>
  )
}
