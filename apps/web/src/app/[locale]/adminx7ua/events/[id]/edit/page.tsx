import { EditEventForm } from "@/components/events/EventForm";

export default async function AdminEditEventPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <EditEventForm eventId={id} returnHref="/adminx7ua/events" />;
}
