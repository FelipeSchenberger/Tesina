import { FormProvider } from "react-hook-form";
import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Form = FormProvider;

export function FormItem({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("grid gap-2", className)} {...props} />;
}

export function FormMessage({ children }: { children?: ReactNode }) {
  if (!children) return null;
  return <p className="text-xs font-medium text-rose-600">{children}</p>;
}
