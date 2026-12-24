import { Suspense } from "react";
import { Loading } from "../../../../components/ui";
import PickupDetail from "./PickupDetail";

export default function PickupPage() {
  return (
    <Suspense fallback={<Loading />}>
      <PickupDetail />
    </Suspense>
  );
}
