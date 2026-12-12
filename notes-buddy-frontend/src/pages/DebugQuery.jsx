import {useState} from "react";
import { runDebugQuery } from "../api/debug";
import QueryInput from "../components/debug/QueryInput";
import ConfigurationPanel from "../components/debug/ConfigurationPanel";
import AnswerPanel from "../components/debug/AnswerPanel";
import QueryPanel from "../components/debug/QueryPanel";
import RetrievalPanel from "../components/debug/RetrievalPanel";
import RerankPanel from "../components/debug/RerankPanel";
import CompressionPanel from "../components/debug/CompressionPanel";

export default function DebugPage() {
    const[question, setQuestion] = useState("");
    const[result, setResult] = useState("");
    const[loading, setLoading] = useState(false);
    const[error, setError] = useState(null);
    const[config, setConfig] = useState({
        rewrite_query: true,
        rerank: true,
        compression: true,
        llm_compression: true,

        top_k: 8,
        vector_limit: 20,
        fts_limit: 20,

        vector_weight: 0.5,
        fts_weight: 0.5,
    });

    const handleSubmit = async(e) => {
        e?.preventDefault();
        if (!question.trim()) return;

        try {
            setLoading(true);
            const response = await runDebugQuery(question, config);
            console.log(response);
            setResult(response)
            setError(null);
        } catch(error) {
            console.error("Debug query failed:", error);
            setError(error.message);
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="max-w-4xl mx-auto p-6">
            <h1 className="text-3xl font-bold mb-6">
                Debug Pipeline
            </h1>

            <QueryInput
                question={question}
                onQuestionChange={setQuestion}
                loading={loading}
                onSubmit={handleSubmit}
            />
            <ConfigurationPanel
                config={config}
                onConfigChange={setConfig}
            />
            <QueryPanel 
                query={result?.query} 
            />
            <RetrievalPanel 
                retrieval={result?.retrieval} 
            />
            <RerankPanel 
                chunks={result?.rerank}
                enabled={config.rerank}
            />
            <CompressionPanel
                compression={result?.compression}
                enabled={config.compression}
            />
            <AnswerPanel 
                answerResult={result?.answer} 
            />

        </div>
    );
}