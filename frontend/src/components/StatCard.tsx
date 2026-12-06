
import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string;
  description: string;
  icon: LucideIcon;
  color: string;
}

export default function StatCard({
  title,
  value,
  description,
  icon: Icon,
  color,
}: StatCardProps) {
  return (
    <div className="group rounded-xl border border-[#DED6C5] bg-[#FFFEFA] p-5 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-[#C6A15B] hover:shadow-lg hover:shadow-[#14243A]/5">

      {/* Card Header */}
      <div className="flex items-center justify-between">

        <p className="text-sm font-semibold text-[#596477]">
          {title}
        </p>

        {/* Icon Container */}
        <div className={`rounded-xl border border-[#C6A15B]/30 bg-[#F8F5EC] p-3 text-[#A9823F] transition-all duration-300 group-hover:bg-[#C6A15B] group-hover:text-[#14243A] ${color}`}>
          <Icon size={22} strokeWidth={2} />
        </div>

      </div>

      {/* Main Statistic */}
      <h3 className="mt-4 text-3xl font-bold tracking-tight text-[#14243A]">
        {value}
      </h3>

      {/* Description */}
      <p className="mt-2 text-xs font-medium leading-relaxed text-[#7A8493]">
        {description}
      </p>

      {/* Decorative Accent */}
      <div className="mt-4 h-1 w-10 rounded-full bg-[#C6A15B] transition-all duration-300 group-hover:w-16" />

    </div>
  );
}
