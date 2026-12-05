import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: '开源项目 - Universe',
  description: '我的开源项目列表',
}

interface GitHubRepo {
  name: string
  description: string | null
  html_url: string
  stargazers_count: number
  language: string | null
  fork: boolean
}

async function getRepos(): Promise<GitHubRepo[]> {
  const username = process.env.GITHUB_USERNAME
  if (!username) return []

  try {
    const res = await fetch(
      `https://api.github.com/users/${username}/repos?per_page=100&sort=stars&direction=desc&type=owner`,
      { next: { revalidate: 3600 } }
    )
    if (!res.ok) return []
    const repos: GitHubRepo[] = await res.json()
    return repos.filter((r) => !r.fork)
  } catch {
    return []
  }
}

export default async function OpenSourcePage() {
  const repos = await getRepos()

  return (
    <div className="mx-auto max-w-4xl px-4 py-16">
      <h1 className="mb-8 text-3xl font-bold">开源项目</h1>
      {repos.length === 0 ? (
        <p className="text-neutral-100">暂无数据</p>
      ) : (
        <div className="grid gap-4">
          {repos.map((repo) => (
            <a
              key={repo.name}
              href={repo.html_url}
              target="_blank"
              rel="noopener noreferrer"
              className="block rounded-lg border border-neutral-200 p-4 transition-all hover:border-primary hover:shadow-sm"
            >
              <div className="mb-2 flex items-center justify-between">
                <h2 className="font-semibold">{repo.name}</h2>
                <span className="text-sm text-neutral-100">⭐ {repo.stargazers_count}</span>
              </div>
              {repo.description && (
                <p className="mb-2 text-sm text-neutral-100">{repo.description}</p>
              )}
              {repo.language && (
                <span className="inline-block rounded bg-primary-lightest px-2 py-1 text-xs text-primary">
                  {repo.language}
                </span>
              )}
            </a>
          ))}
        </div>
      )}
    </div>
  )
}
