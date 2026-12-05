import { getStats, formatNumber } from "@/lib/content";

export default async function Stats() {
  const { docs, projects, stars } = await getStats(process.env.GITHUB_USERNAME);

  const stats = [
    { label: "学习笔记", value: `${docs}` },
    { label: "开源项目", value: `${projects}` },
    { label: "GitHub Stars", value: stars > 0 ? formatNumber(stars) : "0" },
  ];

  return (
    <div className="mx-auto max-w-7xl px-6 lg:px-8">
      <dl className="grid grid-cols-1 gap-x-8 gap-y-10 text-center sm:grid-cols-3">
        {stats.map((stat) => (
          <div key={stat.label} className="flex flex-col gap-y-3">
            <dt className="text-sm text-neutral-100">{stat.label}</dt>
            <dd className="order-first text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
              {stat.value}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
