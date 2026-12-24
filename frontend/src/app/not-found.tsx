import { EmptyState, LinkButton } from "@/components/ui/basics";

export default function NotFound() {
  return (
    <EmptyState title="This page does not exist" action={<LinkButton href="/">Go home</LinkButton>}>
      The link may be old, or the address may have a typo.
    </EmptyState>
  );
}
