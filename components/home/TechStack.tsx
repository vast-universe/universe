import Link from 'next/link'

const techStacks = [
  { name: 'JavaScript', href: '/docs/frontend' },
  { name: 'TypeScript', href: '/docs/frontend' },
  { name: 'React', href: '/docs/frontend/react' },
  { name: 'Next.js', href: '/docs/frontend' },
  { name: 'React Native', href: '/docs/frontend' },
  { name: 'Flutter', href: '/docs/frontend' },
  { name: 'Vue', href: '/docs/frontend' },
  { name: 'Node.js', href: '/docs/backend' },
  { name: 'Python', href: '/docs/backend' },
  { name: 'Java', href: '/docs/backend' },
  { name: 'Go', href: '/docs/backend' },
  { name: 'Docker', href: '/docs/devops' },
  { name: '前往路线图', href: '/docs', highlight: true },
]

export default function TechStack() {
  return (
    <div className="mx-auto max-w-7xl px-6 py-24 lg:px-8">
      <div className="mx-auto max-w-2xl text-center mb-12">
        <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">技术栈</h2>
        <p className="mt-4 text-neutral-100">正在学习和使用的技术</p>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {techStacks.map((tech) => (
          <Link
            key={tech.name}
            href={tech.href}
            className={`group relative flex items-center justify-between rounded-lg border px-4 py-3 transition-all hover:-translate-y-0.5 hover:shadow-md ${
              tech.highlight
                ? 'border-primary bg-primary/5 hover:bg-primary/10'
                : 'border-neutral-200 bg-background hover:border-primary'
            }`}
          >
            <span className={`text-sm font-medium ${tech.highlight ? 'text-primary' : ''}`}>
              {tech.name}
            </span>
            <svg
              className={`h-4 w-4 opacity-50 transition-opacity group-hover:opacity-100 ${
                tech.highlight ? 'text-primary' : 'text-neutral-100'
              }`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z"
              />
            </svg>
          </Link>
        ))}
      </div>
    </div>
  )
}
