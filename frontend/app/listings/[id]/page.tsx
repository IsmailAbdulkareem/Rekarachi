import { Suspense } from "react";
import { Loading } from "../../../components/ui";
import ListingDetail from "./ListingDetail";

export default function ListingPage() {
  return (
    <Suspense fallback={<Loading />}>
      <ListingDetail />
    </Suspense>
  );
}
