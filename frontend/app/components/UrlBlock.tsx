import { useEffect, useState } from "react";
import { FaClipboard } from "react-icons/fa";

type UrlBlockProps = {
    url: string;
};

export default function UrlBlock({ url }: UrlBlockProps) {
    const [copied, setCopied] = useState(false);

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
        <div className="mb-8">
            <button
                className={`btn btn-sm mb-2 ${copied ? "btn-success" : "btn-primary"}`}
                onClick={handleCopy}
            >
                <span className="inline-flex items-center gap-1">
                    <FaClipboard size={16} /> {copied ? "Copied!" : "Copy URL"}
                </span>
            </button>
            <div className="break-all">{url}</div>
        </div>
    );
}