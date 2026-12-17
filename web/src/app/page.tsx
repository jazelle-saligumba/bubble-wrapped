import { BubbleWrappedApp } from "@/components/BubbleWrappedApp";
import { sampleStats } from "@/generated/sampleStats";

export default function Home() {
  return <BubbleWrappedApp stats={sampleStats} />;
}
