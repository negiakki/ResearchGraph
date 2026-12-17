import { Suspense } from "react";
import { Explore } from "../../components/explore";

export default function ExplorePage() {
  return <Suspense fallback={<p className="content-width route-content">Loading Explore…</p>}><Explore /></Suspense>;
}
