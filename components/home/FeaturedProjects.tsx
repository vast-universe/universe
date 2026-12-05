"use client";

import Link from "next/link";
import { MorphingParticles } from "@/components/effects/MorphingParticles";

interface Project {
  slug: string;
  title: string;
  description: string;
  tags: string[];
}

export default function FeaturedProjects({ projects }: { projects?: Project[] }) {
  const displayProjects = projects || [];

  return (
    <div className="relative">
      <div className="absolute inset-0 grid grid-cols-1 md:grid-cols-2">
        <div className="relative aspect-square md:aspect-auto md:h-full">
          <MorphingParticles texturePath="/textures/icons/huang.png" density={250} transparent />
        </div>
        <div className="relative aspect-square md:aspect-auto md:h-full">
          <MorphingParticles texturePath="/textures/icons/peng.png" density={250} transparent />
        </div>
      </div>

      <div className="relative z-10 mx-auto max-w-7xl px-6 py-24 lg:px-8 pointer-events-none">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">精选项目</h2>
          <p className="mt-4 text-neutral-100">一些我引以为豪的作品</p>
        </div>

        <div className="mx-auto mt-16 grid max-w-5xl grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-3">
          {displayProjects.map((project) => (
            <Link
              key={project.slug}
              href={`/projects/${project.slug}`}
              className="group relative rounded-2xl border border-neutral-200 bg-background/80 backdrop-blur-sm p-6 transition-all hover:-translate-y-1 hover:border-primary hover:shadow-xl pointer-events-auto"
            >
              <h3 className="text-lg font-semibold group-hover:text-primary">
                {project.title}
              </h3>
              <p className="mt-3 text-sm text-neutral-100">{project.description}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                {project.tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-full bg-primary/10 px-2.5 py-0.5 text-xs font-medium text-primary"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            </Link>
          ))}
        </div>

        <div className="mt-10 text-center">
          <Link href="/projects" className="text-sm font-semibold text-primary hover:text-primary-dark pointer-events-auto">
            查看全部项目 <span aria-hidden="true">→</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
