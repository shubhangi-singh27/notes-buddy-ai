import api from "./axios";


export async function runDebugQuery(question, config) {
    const response = await api.post("/search/debug/query/", {
        question,
        ...config,
    });
    return response.data;
}