
import { useQuery } from "@tanstack/react-query";
import { api } from "./client";

export const documentKeys = {
    all: ["documents"] as const,
    list: (limit: number, offset: number) =>
        ["documents", limit, offset] as const,
};

export function useDocuments(limit = 20, offset = 0) {
    return useQuery({
        queryKey: documentKeys.list(limit, offset),
        queryFn: async ({ signal }) => {
            const { data, error, response } = await api.GET("/documents", {
                params: {
                    query: { limit, offset },
                },
                signal,
            });

            if (error) {
                throw new Error(
                    `Failed to load documents (${response.status})`,
                );
            }

            return data;
        },
    });
}
