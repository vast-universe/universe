import fs from 'fs'
import path from 'path'

const contentDirectory = path.join(process.cwd(), 'content')
const docsDirectory = path.join(contentDirectory, 'docs')
const projectsDirectory = path.join(contentDirectory, 'projects')

export interface Frontmatter {
  title?: string
  description?: string
  date?: string
  tags?: string[]
  [key: string]: unknown
}

export interface ContentItem {
  slug: string
  frontmatter: Frontmatter
}

/**
 * 从 MDX 文件内容中解析 frontmatter
 */
function parseFrontmatter(content: string): Frontmatter {
  const match = content.match(/^---\s*\n([\s\S]*?)\n---/)
  if (!match) {
    // 没有 frontmatter，尝试从第一个 # 标题提取 title
    const titleMatch = content.match(/^#\s+(.+)$/m)
    return titleMatch ? { title: titleMatch[1].trim() } : {}
  }

  const fm: Frontmatter = {}
  const lines = match[1].split('\n')

  for (const line of lines) {
    const kvMatch = line.match(/^(\w+):\s*(.+)$/)
    if (!kvMatch) continue
    const [, key, rawValue] = kvMatch
    let value: unknown = rawValue.trim()

    // 去掉引号
    if (
      (typeof value === 'string' && value.startsWith("'") && value.endsWith("'")) ||
      (typeof value === 'string' && value.startsWith('"') && value.endsWith('"'))
    ) {
      value = (value as string).slice(1, -1)
    }

    // 解析数组 ['a', 'b']
    if (typeof value === 'string' && value.startsWith('[')) {
      try {
        value = JSON.parse(value.replace(/'/g, '"'))
      } catch {
        // keep as string
      }
    }

    fm[key] = value
  }

  return fm
}

/**
 * 递归获取目录下所有 MDX 文件
 */
function getMdxFilesRecursive(directory: string, basePath = ''): string[] {
  if (!fs.existsSync(directory)) return []

  const entries = fs.readdirSync(directory, { withFileTypes: true })
  const files: string[] = []

  for (const entry of entries) {
    const relativePath = basePath ? `${basePath}/${entry.name}` : entry.name
    if (entry.isDirectory()) {
      files.push(...getMdxFilesRecursive(path.join(directory, entry.name), relativePath))
    } else if (entry.name.endsWith('.mdx')) {
      files.push(relativePath.replace(/\.mdx$/, ''))
    }
  }

  return files
}

/**
 * 获取指定目录下所有 MDX 文件的 slug 列表（非递归）
 */
function getMdxSlugs(directory: string): string[] {
  if (!fs.existsSync(directory)) return []
  const files = fs.readdirSync(directory)
  return files
    .filter((file) => file.endsWith('.mdx'))
    .map((file) => file.replace(/\.mdx$/, ''))
}


/**
 * 获取所有文档的 slug 列表（递归，包含子目录）
 */
export function getDocSlugs(): string[] {
  return getMdxFilesRecursive(docsDirectory)
}

/**
 * 获取所有文档及其 frontmatter
 */
export function getAllDocs(): ContentItem[] {
  const slugs = getDocSlugs()
  return slugs.map((slug) => {
    const filePath = path.join(docsDirectory, `${slug}.mdx`)
    const content = fs.readFileSync(filePath, 'utf-8')
    return { slug, frontmatter: parseFrontmatter(content) }
  })
}

/**
 * 获取所有技术栈分类
 */
export function getDocCategories(): string[] {
  if (!fs.existsSync(docsDirectory)) return []
  const entries = fs.readdirSync(docsDirectory, { withFileTypes: true })
  return entries.filter((e) => e.isDirectory()).map((e) => e.name)
}

/**
 * 获取指定分类下的文档
 */
export function getDocsByCategory(category: string): string[] {
  return getMdxSlugs(path.join(docsDirectory, category))
}

/**
 * 获取所有项目的 slug 列表
 */
export function getProjectSlugs(): string[] {
  return getMdxSlugs(projectsDirectory)
}

/**
 * 获取所有项目及其 frontmatter
 */
export function getAllProjects(): ContentItem[] {
  const slugs = getProjectSlugs()
  return slugs
    .map((slug) => {
      const filePath = path.join(projectsDirectory, `${slug}.mdx`)
      const content = fs.readFileSync(filePath, 'utf-8')
      return { slug, frontmatter: parseFrontmatter(content) }
    })
    .sort((a, b) => {
      const da = a.frontmatter.date || ''
      const db = b.frontmatter.date || ''
      return db.localeCompare(da)
    })
}

/**
 * 获取文档数量
 */
export function getDocCount(): number {
  return getDocSlugs().length
}

/**
 * 获取项目数量
 */
export function getProjectCount(): number {
  return getProjectSlugs().length
}

/**
 * 获取 GitHub 用户的总 stars 数
 */
export async function getGitHubStars(username: string): Promise<number> {
  try {
    const res = await fetch(
      `https://api.github.com/users/${username}/repos?per_page=100&type=owner`,
      { next: { revalidate: 3600 } }
    )
    if (!res.ok) return 0
    const repos = await res.json()
    return repos.reduce(
      (sum: number, repo: { stargazers_count: number }) => sum + repo.stargazers_count,
      0
    )
  } catch {
    return 0
  }
}

/**
 * 格式化数字显示
 */
export function formatNumber(num: number): string {
  if (num >= 1000) {
    return (num / 1000).toFixed(1).replace(/\.0$/, '') + 'k'
  }
  return num.toString()
}

/**
 * 获取统计数据
 */
export async function getStats(githubUsername?: string) {
  const stars = githubUsername ? await getGitHubStars(githubUsername) : 0
  return {
    docs: getDocCount(),
    projects: getProjectCount(),
    stars,
  }
}

/**
 * 构建文档侧边栏结构
 */
export function getDocsSidebar(): { title: string; items: { slug: string; title: string }[] }[] {
  const sections: { title: string; items: { slug: string; title: string }[] }[] = []

  // 顶层 MDX 文件
  const topLevelFiles = fs.existsSync(docsDirectory)
    ? fs.readdirSync(docsDirectory).filter((f) => f.endsWith('.mdx'))
    : []

  if (topLevelFiles.length > 0) {
    sections.push({
      title: '入门',
      items: topLevelFiles.map((f) => {
        const slug = f.replace(/\.mdx$/, '')
        const content = fs.readFileSync(path.join(docsDirectory, f), 'utf-8')
        const fm = parseFrontmatter(content)
        return { slug, title: fm.title || slug }
      }),
    })
  }

  // 递归扫描子目录
  if (fs.existsSync(docsDirectory)) {
    const categories = fs.readdirSync(docsDirectory, { withFileTypes: true }).filter((e) => e.isDirectory())

    for (const category of categories) {
      const categoryPath = path.join(docsDirectory, category.name)
      const items = collectDocsFromDir(categoryPath, category.name)
      if (items.length > 0) {
        sections.push({
          title: formatCategoryTitle(category.name),
          items,
        })
      }
    }
  }

  return sections
}

function collectDocsFromDir(dir: string, basePath: string): { slug: string; title: string }[] {
  const items: { slug: string; title: string }[] = []
  const entries = fs.readdirSync(dir, { withFileTypes: true })

  for (const entry of entries) {
    if (entry.isFile() && entry.name.endsWith('.mdx')) {
      const slug = `${basePath}/${entry.name.replace(/\.mdx$/, '')}`
      const content = fs.readFileSync(path.join(dir, entry.name), 'utf-8')
      const fm = parseFrontmatter(content)
      items.push({ slug, title: fm.title || entry.name.replace(/\.mdx$/, '') })
    } else if (entry.isDirectory()) {
      items.push(...collectDocsFromDir(path.join(dir, entry.name), `${basePath}/${entry.name}`))
    }
  }

  return items
}

function formatCategoryTitle(name: string): string {
  const map: Record<string, string> = {
    frontend: '前端',
    backend: '后端',
    devops: 'DevOps',
    tools: '工具',
    react: 'React',
    typescript: 'TypeScript',
    'react-native': 'React Native',
    nextjs: 'Next.js',
    nodejs: 'Node.js',
    database: '数据库',
    docker: 'Docker',
    cicd: 'CI/CD',
    git: 'Git',
    vscode: 'VS Code',
    browser: '浏览器',
  }
  return map[name] || name.charAt(0).toUpperCase() + name.slice(1)
}
