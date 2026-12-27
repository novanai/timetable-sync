import { Button, Group, Text } from "@mantine/core";
import { IconClipboard } from "@tabler/icons-react";
import { useEffect, useState } from "react";

type UrlBlockProps = {
    url: string;
};

/** A "copy URL" button plus the URL text it copies. */
export default function UrlBlock({ url }: UrlBlockProps) {
    const [copied, setCopied] = useState(false);

    // Reset the "Copied!" feedback if the URL changes while it's showing.
    useEffect(() => setCopied(false), [url]);

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(url);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch (err) {
            console.error("Copy failed", err);
        }
    };

    return (
        <div style={{ marginBottom: "2rem" }}>
            <Group gap="xs" wrap="nowrap" align="flex-start">
                <Button
                    size="compact-sm"
                    color={copied ? "teal" : undefined}
                    onClick={handleCopy}
                    leftSection={<IconClipboard size={16} />}
                >
                    {copied ? "Copied!" : "Copy URL"}
                </Button>
                <Text style={{ flex: 1, overflowWrap: "anywhere" }}>{url}</Text>
            </Group>
        </div>
    );
}
