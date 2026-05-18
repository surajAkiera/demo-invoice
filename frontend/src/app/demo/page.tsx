"use client";

import dynamic from "next/dynamic";


const FrozenDemo = dynamic(
  () => import("@/demo/aarama-demo-v4").then(m => ({ default: m.DemoShell })),
  {
    ssr: false,
    loading: () => (
      <div style={{ display: "flex", height: "100vh", alignItems: "center", justifyContent: "center", background: "#FAFAF8", color: "#6B6B68", fontSize: 12, fontFamily: "system-ui" }}>
        Loading demo…
      </div>
    ),
  }
);

export default function DemoPage() {
  return <FrozenDemo />;
}
