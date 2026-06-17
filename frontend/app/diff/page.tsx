import DiffClient from "./DiffClient";

interface Props {
  searchParams: Promise<{ left?: string }>;
}

export default async function DiffPage({ searchParams }: Props) {
  const { left } = await searchParams;
  return <DiffClient left={left} />;
}
