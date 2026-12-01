import { Outlet } from "react-router-dom";
import { Header } from "@/components/layout/Header";
import { Sidebar } from "@/components/layout/Sidebar";

export function AppLayout() {
  return (
    <div className="min-h-screen bg-[#f7f7f4] text-stone-950">
      <Header />
      <div className="mx-auto flex min-h-[calc(100vh-72px)] max-w-[1600px]">
        <Sidebar />
        <main className="min-w-0 flex-1 px-5 py-8 sm:px-8 lg:px-10 lg:py-10"><Outlet /></main>
      </div>
    </div>
  );
}
