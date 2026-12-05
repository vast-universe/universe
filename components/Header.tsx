'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { useState, useEffect } from 'react'
import ThemeToggle from '@/components/ThemeToggle'

const navItems = [
  { href: '/', label: '首页' },
  { href: '/docs', label: '文档' },
  { href: '/projects', label: '作品' },
  { href: '/opensource', label: '开源' },
]

export default function Header() {
  const pathname = usePathname()
  const [scrolled, setScrolled] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 10)
    }
    window.addEventListener('scroll', handleScroll)
    handleScroll()
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  // 路由变化时关闭菜单
  useEffect(() => {
    setMenuOpen(false)
  }, [pathname])

  // 菜单打开时禁止滚动
  useEffect(() => {
    if (menuOpen) {
      document.body.style.overflow = 'hidden'
    } else {
      document.body.style.overflow = ''
    }
    return () => {
      document.body.style.overflow = ''
    }
  }, [menuOpen])

  return (
    <>
      <header className={`fixed top-0 left-0 right-0 z-[100] border-b transition-all duration-300 ${
        scrolled 
          ? 'border-neutral-200 bg-background/95 backdrop-blur-md shadow-sm' 
          : 'border-neutral-300 bg-background/80 backdrop-blur-sm'
      }`}>
        <nav className="mx-auto flex h-14 max-w-4xl items-center justify-between px-4">
          <Link href="/" className="flex items-center gap-2 text-lg font-extrabold text-primary">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/earth.svg" alt="Earth" className="h-6 w-6" />
            Universe
          </Link>
          
          {/* 桌面端导航 */}
          <div className="hidden md:flex items-center gap-6">
            <ul className="flex gap-6">
              {navItems.map((item) => (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className={`text-sm transition-colors hover:text-primary ${
                      (item.href === '/' ? pathname === '/' : pathname === item.href || pathname.startsWith(item.href + '/'))
                        ? 'text-primary font-semibold'
                        : 'text-neutral-100'
                    }`}
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
            <ThemeToggle />
          </div>

          {/* 移动端：主题切换 + 汉堡按钮 */}
          <div className="flex md:hidden items-center gap-4">
            <ThemeToggle />
            <button
              onClick={() => setMenuOpen(!menuOpen)}
              className="p-2 text-foreground"
              aria-label="菜单"
            >
              <svg
                className="w-6 h-6"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                {menuOpen ? (
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                ) : (
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                )}
              </svg>
            </button>
          </div>
        </nav>
      </header>

      {/* 遮罩层 */}
      <div
        className={`fixed inset-0 bg-black/50 z-[90] transition-opacity duration-300 md:hidden ${
          menuOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'
        }`}
        onClick={() => setMenuOpen(false)}
      />

      {/* 侧滑菜单 */}
      <div
        className={`fixed top-0 right-0 h-full w-72 bg-background border-l border-neutral-300 shadow-2xl z-[110] transform transition-transform duration-300 ease-out md:hidden ${
          menuOpen ? 'translate-x-0' : 'translate-x-full'
        }`}
      >
        {/* 菜单头部 */}
        <div className="flex items-center justify-between px-6 h-14 border-b border-neutral-300">
          <span className="text-lg font-bold text-primary">导航</span>
          <button
            onClick={() => setMenuOpen(false)}
            className="p-2 rounded-full hover:bg-neutral-300 transition-colors"
            aria-label="关闭菜单"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* 导航列表 */}
        <div className="px-4 py-6">
          <ul className="space-y-1">
            {navItems.map((item, index) => (
              <li key={item.href} style={{ animationDelay: `${index * 50}ms` }} className={menuOpen ? 'animate-fade-in' : ''}>
                <Link
                  href={item.href}
                  onClick={() => setMenuOpen(false)}
                  className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-all ${
                    (item.href === '/' ? pathname === '/' : pathname === item.href || pathname.startsWith(item.href + '/'))
                      ? 'bg-primary/10 text-primary font-semibold'
                      : 'text-foreground hover:bg-neutral-300'
                  }`}
                >
                  {item.label}
                  {(item.href === '/' ? pathname === '/' : pathname === item.href || pathname.startsWith(item.href + '/')) && (
                    <span className="ml-auto w-1.5 h-1.5 rounded-full bg-primary" />
                  )}
                </Link>
              </li>
            ))}
          </ul>
        </div>

        {/* 底部装饰 */}
        <div className="absolute bottom-8 left-0 right-0 px-6">
          <div className="h-px bg-gradient-to-r from-transparent via-neutral-200 to-transparent" />
          <p className="mt-4 text-xs text-neutral-100 text-center">© {new Date().getFullYear()} Universe. All rights reserved.</p>
        </div>
      </div>
    </>
  )
}
