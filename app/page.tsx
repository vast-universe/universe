import {
  Hero,
  Stats,
  FeaturedProjects,
  RecentPosts,
  ContactCTA,
  TechStack,
} from "@/components/home";
import { getAllProjects, getAllDocs } from "@/lib/content";

export default function Home() {
  const projects = getAllProjects().slice(0, 3).map((p) => ({
    slug: p.slug,
    title: p.frontmatter.title || p.slug,
    description: p.frontmatter.description || '',
    tags: (p.frontmatter.tags as string[]) || [],
  }));

  const recentPosts = getAllDocs()
    .filter((d) => d.frontmatter.date)
    .sort((a, b) => (b.frontmatter.date || '').localeCompare(a.frontmatter.date || ''))
    .slice(0, 5)
    .map((d) => ({
      slug: d.slug,
      title: d.frontmatter.title || d.slug,
      date: d.frontmatter.date || '',
    }));

  return (
    <div className="bg-background">
      <Hero />
      <Stats />
      <FeaturedProjects projects={projects} />
      <TechStack />
      <RecentPosts posts={recentPosts} />
      <ContactCTA />
    </div>
  );
}
