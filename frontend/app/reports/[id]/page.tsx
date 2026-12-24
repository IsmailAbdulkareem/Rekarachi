import { Suspense } from "react";
import { Loading } from "../../../components/ui";
import ReportView from "./ReportView";

export default function ReportPage() {
  return <Suspense fallback={<Loading />}><ReportView /></Suspense>;
}
