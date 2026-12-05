import { notFound } from 'next/navigation'
import { getDocSlugs } from '@/lib/content'

interface Props {
  params: Promise<{ slug: string[] }>
}

export default async function DocPage({ params }: Props) {
  const { slug } = await params
  const slugPath = slug.join('/')

  try {
    const { default: Post } = await import(`@/content/docs/${slugPath}.mdx`)
    return <Post />
  } catch {
    notFound()
  }
}

export function generateStaticParams() {
  const slugs = getDocSlugs()
  return slugs.map((slug) => ({
    slug: slug.split('/'),
  }))
}

export const dynamicParams = false
