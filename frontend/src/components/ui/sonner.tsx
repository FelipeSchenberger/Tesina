import { Toaster as SonnerToaster, type ToasterProps } from "sonner";

export function Toaster(props: ToasterProps) {
  return <SonnerToaster richColors position="top-right" toastOptions={{ className: "!rounded-xl" }} {...props} />;
}
