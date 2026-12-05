import Link from 'next/link'
import { notFound } from 'next/navigation'
import { getProjectSlugs } from '@/lib/content'

export default async function ProjectPage({
  params,
}: {
  params: Promise<{ id: string }>
}) {
  const { id } = await params

  try {
    const { default: Post } = await import(`@/content/projects/${id}.mdx`)
    return (
      <div className="mx-auto max-w-4xl px-4 py-16">
        <Link
          href="/projects"
          className="mb-8 inline-block text-sm text-neutral-100 hover:text-primary"
        >
          ← 返回作品列表
        </Link>
        <article className="prose prose-neutral max-w-none dark:prose-invert">
          <Post />
        </article>
      </div>
    )
  } catch {
    notFound()
  }
}

export function generateStaticParams() {
  return getProjectSlugs().map((id) => ({ id }))
}

export const dynamicParams = false
