
export interface SSEEvent {
    event: string;
    data: string;
}

export async function* readSSE(
    response: Response,
): AsyncGenerator<SSEEvent> {
    if (!response.ok) {
        throw new Error(
            `HTTP ${response.status}: ${response.statusText}`,
        );
    }

    if (!response.body) {
        throw new Error("Response body is not available.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    let buffer = "";
    let eventName = "message";
    let dataLines: string[] = [];

    function processFrame(): SSEEvent | null {
        if (dataLines.length === 0) {
            eventName = "message";
            return null;
        }

        const result: SSEEvent = {
            event: eventName,
            data: dataLines.join("\n"),
        };

        eventName = "message";
        dataLines = [];

        return result;
    }

    function processLine(line: string): SSEEvent | null {
        if (line === "") {
            return processFrame();
        }

        if (line.startsWith(":")) {
            return null;
        }

        const colon = line.indexOf(":");
        const field = colon === -1 ? line : line.slice(0, colon);
        const rawValue = colon === -1 ? "" : line.slice(colon + 1);

        const value = rawValue.startsWith(" ")
            ? rawValue.slice(1)
            : rawValue;

        if (field === "event") {
            eventName = value;
        } else if (field === "data") {
            dataLines.push(value);
        }

        return null;
    }

    try {
        while (true) {
            const { value, done } = await reader.read();

            buffer += done
                ? decoder.decode()
                : decoder.decode(value, { stream: true });

            const lines = buffer.split(/\r\n|\r|\n/);
            buffer = lines.pop() ?? "";

            for (const line of lines) {
                const event = processLine(line);

                if (event) {
                    yield event;
                }
            }

            if (done) {
                if (buffer.length > 0) {
                    const event = processLine(buffer);
                    if (event) yield event;
                }

                const finalEvent = processFrame();
                if (finalEvent) yield finalEvent;

                break;
            }
        }
    } finally {
        reader.releaseLock();
    }
}
