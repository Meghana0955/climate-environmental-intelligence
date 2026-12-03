import { Suspense } from "react";
import { ChatView } from "@/components/ChatView";

export const metadata = { title: "Ask — Climate Almanac" };

export default function ChatPage() {
  // useSearchParams (for ?q= hand-offs) needs a Suspense boundary.
  return (
    <Suspense fallback={null}>
      <ChatView />
    </Suspense>
  );
}
