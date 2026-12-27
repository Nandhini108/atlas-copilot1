
import { describe, expect, it } from "vitest";
import {
    chatReducer,
    initialChatState,
} from "./chatReducer";
import type { Message } from "./chatReducer";

describe("chatReducer", () => {
    it("adds a user message and starts loading", () => {
        const message: Message = {
            id: "user-1",
            role: "user",
            content: "Explain React",
            status: "sending",
        };

        const state = chatReducer(initialChatState, {
            type: "MESSAGE_SENT",
            payload: message,
        });

        expect(state.messages).toHaveLength(1);
        expect(state.isLoading).toBe(true);
        expect(state.messages[0].content).toBe("Explain React");
    });

    it("appends streamed tokens to the assistant message", () => {
        const assistant: Message = {
            id: "assistant-1",
            role: "assistant",
            content: "",
            status: "streaming",
        };

        const started = chatReducer(initialChatState, {
            type: "STREAM_STARTED",
            payload: assistant,
        });

        const firstToken = chatReducer(started, {
            type: "TOKEN_RECEIVED",
            payload: "Hello ",
        });

        const secondToken = chatReducer(firstToken, {
            type: "TOKEN_RECEIVED",
            payload: "World",
        });

        expect(secondToken.messages[0].content).toBe("Hello World");
    });

    it("appends live agent decision-log entries", () => {
        const assistant: Message = {
            id: "assistant-1",
            role: "assistant",
            content: "",
            status: "streaming",
        };
        const started = chatReducer(initialChatState, {
            type: "STREAM_STARTED",
            payload: assistant,
        });
        const stepped = chatReducer(started, {
            type: "AGENT_STEP_RECEIVED",
            payload: {
                step: 1,
                action: "calculator",
                summary: "Calculating the requested expression.",
                tool_input: "6 * 7",
                observation: "Result: 42",
                citations: [],
            },
        });

        expect(stepped.messages[0].agentTrace).toHaveLength(1);
        expect(stepped.messages[0].agentTrace?.[0].observation).toBe(
            "Result: 42",
        );
    });

    it("stores the run ID for a resumable agent response", () => {
        const started = chatReducer(initialChatState, {
            type: "STREAM_STARTED",
            payload: {
                id: "assistant-1",
                role: "assistant",
                content: "",
                status: "streaming",
            },
        });
        const tracked = chatReducer(started, {
            type: "AGENT_RUN_ID_RECEIVED",
            payload: "run-1",
        });

        expect(tracked.messages[0].agentRunId).toBe("run-1");
    });

    it("preserves partial response when streaming fails", () => {
        const assistant: Message = {
            id: "assistant-1",
            role: "assistant",
            content: "",
            status: "streaming",
        };

        const started = chatReducer(initialChatState, {
            type: "STREAM_STARTED",
            payload: assistant,
        });

        const partial = chatReducer(started, {
            type: "TOKEN_RECEIVED",
            payload: "Partial response",
        });

        const failed = chatReducer(partial, {
            type: "STREAM_FAILED",
            payload: "Connection failed",
        });

        expect(failed.messages[0].content).toBe("Partial response");
        expect(failed.messages[0].status).toBe("failed");
        expect(failed.error).toBe("Connection failed");
        expect(failed.isLoading).toBe(false);
    });

    it("marks the assistant response as stopped", () => {
        const assistant: Message = {
            id: "assistant-1",
            role: "assistant",
            content: "Partial answer",
            status: "streaming",
        };

        const started = chatReducer(initialChatState, {
            type: "STREAM_STARTED",
            payload: assistant,
        });

        const stopped = chatReducer(started, {
            type: "STREAM_STOPPED",
        });

        expect(stopped.messages[0].content).toBe("Partial answer");
        expect(stopped.messages[0].status).toBe("stopped");
        expect(stopped.isLoading).toBe(false);
    });

    it("clears an existing error", () => {
        const failed = chatReducer(initialChatState, {
            type: "STREAM_FAILED",
            payload: "Request failed",
        });

        const cleared = chatReducer(failed, {
            type: "CLEAR_ERROR",
        });

        expect(cleared.error).toBeNull();
    });
});
