import { AnalysisResultReview } from "@/components/AnalysisResultReview";
import { getAnalysisResultReviewForExperiment } from "@/features/analysis";

type PageProps = {
  params: {
    id: string;
  };
};

export default function AnalysisPage({ params }: PageProps) {
  const review = getAnalysisResultReviewForExperiment(params.id);

  return <AnalysisResultReview experimentId={params.id} review={review} />;
}
