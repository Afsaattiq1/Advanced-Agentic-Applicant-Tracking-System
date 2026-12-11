import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ScoreRing } from "../../components/ui/ScoreRing";
import { EmptyState } from "../../components/ui/Feedback";

describe("Indigo ATS UI Components", () => {
  it("renders ScoreRing with accessible label", () => {
    render(<ScoreRing score={86.5} />);
    expect(screen.getByLabelText(/Score 86.5 out of 100/i)).toBeInTheDocument();
  });

  it("renders EmptyState with title and description", () => {
    render(
      <EmptyState
        title="No candidates"
        description="Upload resumes to begin."
      />
    );
    expect(screen.getByText("No candidates")).toBeInTheDocument();
    expect(screen.getByText("Upload resumes to begin.")).toBeInTheDocument();
  });
});
