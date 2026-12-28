import type { Route } from "./+types/home";
import { Anchor, Container, Title } from "@mantine/core";
import { Link } from "react-router";

export function meta(_args: Route.MetaArgs) {
  return [
    { title: "TimetableSync" },
    { name: "description", content: "A better way to view your timetable, with the ability to integrate with 3rd party services." },
    { property: "og:title", content: "TimetableSync" },
    { property: "og:description", content: "A better way to view your timetable, with the ability to integrate with 3rd party services." },
  ];
}

const listStyle = { marginLeft: "1.25rem", marginBottom: "0.75rem" } as const;

export default function Home() {
  return (
    <Container size="sm" style={{ overflowWrap: "anywhere" }}>
      <Title order={2} mb="xs">
        Add to Google Calendar
      </Title>
      <ol style={listStyle}>
        <li>
          On your computer, open <Anchor href="https://calendar.google.com/" target="_blank" rel="noopener noreferrer">Google Calendar</Anchor>
        </li>
        <li>Go to Settings &gt; Add Calendar &gt; From URL</li>
        <li>
          Enter the calendar's address, which you can <Anchor component={Link} to="/generator">generate here</Anchor>
        </li>
      </ol>
      <p>To make sure you calendar syncs on mobile devices:</p>
      <ul style={listStyle}>
        <li>
          On Android devices: open Google Calendar, go to settings, select the calendar and enable the "Sync" option
        </li>
        <li>
          On Apple devices: go to <Anchor href="https://calendar.google.com/calendar/syncselect" target="_blank" rel="noopener noreferrer">
            https://calendar.google.com/calendar/syncselect</Anchor>, select the calendar(s) you want to sync, and then save
        </li>
      </ul>
      <br />

      <Title order={2} mb="xs">
        Add to Apple Calendar
      </Title>
      <ol style={listStyle}>
        <li>On your Apple device, open the Calendar app</li>
        <li>
          Go to Calendars &gt; Add Calendar &gt; Add Subscription Calendar
        </li>
        <li>
          Enter the calendar's address, which you can <Anchor component={Link} to="/generator">generate here</Anchor>,
          and then click "Subscribe"
        </li>
      </ol>
      <br />

      <Title order={2} mb="xs">
        Download an iCal file
      </Title>
      <p>
        If you want to download an iCal file, just go to the calendar's address,
        which you can <Anchor component={Link} to="/generator">generate here</Anchor>,
        and download the generated iCal file when prompted.
      </p>
    </Container>
  );
}
