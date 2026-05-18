import { redirect } from "next/navigation";

// Root simply forwards to the demo — that's the entire product surface today.
// When we add real onboarding flows, root will become a marketing landing instead.
export default function RootPage() {
  redirect("/demo");
}
