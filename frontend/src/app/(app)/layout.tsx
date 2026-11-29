import Rail from "@/components/Rail";
import TopBar from "@/components/TopBar";
import Footer from "@/components/Footer";
import DemoGate from "@/components/DemoGate";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <DemoGate>
      <div className="flex">
        <Rail />
        <div className="flex-1 min-h-screen flex flex-col" style={{ marginLeft: "var(--shell-rail-w)" }}>
          <TopBar />
          <main className="px-6 pb-10 pt-2 max-w-7xl mx-auto w-full flex-1">
            {children}
          </main>
          <Footer />
        </div>
      </div>
    </DemoGate>
  );
}