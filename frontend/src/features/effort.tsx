import Link from "next/link";
import type { Effort } from "@/lib/types";

export function EffortTable({ effort }: { effort: Effort }) {
  return (
    <>
      <p>
        <strong className="font-display text-lg font-semibold">
          {effort.low}-{effort.high} hours
        </strong>
        {effort.weeks_low !== null && ` of study and practice. At ${effort.hours_per_week} hours a week, that is ${effort.weeks_low === effort.weeks_high ? effort.weeks_low : `${effort.weeks_low} to ${effort.weeks_high}`} weeks.`}
      </p>
      <table className="mt-4 w-full text-[15px]">
        <thead>
          <tr className="text-muted border-line border-b text-left text-sm">
            <th scope="col" className="py-2 font-medium">
              Activity
            </th>
            <th scope="col" className="py-2 text-right font-medium">
              Hours
            </th>
          </tr>
        </thead>
        <tbody>
          {effort.tasks.map((t) => (
            <tr key={t.task} className="border-line/50 border-b">
              <td className="py-2.5 pr-3">
                {t.skill ? (
                  <Link href={`/learn/${t.skill}`} className="hover:underline">
                    {t.task}
                  </Link>
                ) : (
                  t.task
                )}
              </td>
              <td className="py-2.5 text-right whitespace-nowrap tabular-nums">
                {Math.round(t.low)}-{Math.round(t.high)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <ul className="text-muted mt-4 list-disc space-y-1 pl-5 text-sm">
        {effort.assumptions.map((a) => (
          <li key={a}>{a}</li>
        ))}
      </ul>
    </>
  );
}
