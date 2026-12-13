import StageCard from "./StageCard";

function LLMCompressionPanel({ llmCompression }) {
    if (!llmCompression) return null;

    const meta = llmCompression.meta || {};
    const inputChunks = llmCompression.input_chunks || [];

    // Disabled is determined by the response from run_debug_pipeline.
    const isDisabled =
        llmCompression.executed === false &&
        llmCompression.reason === "disabled";

    // Skipped is determined by llm_compress_context.
    const wasSkipped = meta.skipped === true;

    const status = isDisabled
        ? "Disabled"
        : wasSkipped
            ? "Skipped"
            : "Executed";

    const reason = isDisabled
        ? llmCompression.reason
        : meta.reason;

    const renderText = (text) => (
        <pre className="whitespace-pre-wrap break-words text-sm bg-gray-50 rounded-lg p-4 max-h-96 overflow-y-auto">
            {text || "No text available."}
        </pre>
    );

    return (
        <StageCard title="LLM Context Compression">
            {/* Execution Status */}
            <div className="mb-5 border rounded-lg p-3">
                <p className="text-xs text-gray-500">Execution Status</p>
                <p className="text-lg font-semibold">{status}</p>

                {reason && (
                    <p className="text-sm text-gray-500 mt-1">
                        Reason: {reason}
                    </p>
                )}
            </div>

            {!isDisabled && (
                <>
                    {/* Metadata */}
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 mb-5">
                        <div className="border rounded-lg p-3">
                            <p className="text-xs text-gray-500">
                                Input Tokens
                            </p>
                            <p className="text-lg font-semibold">
                                {llmCompression.input_tokens ?? "N/A"}
                            </p>
                        </div>

                        <div className="border rounded-lg p-3">
                            <p className="text-xs text-gray-500">Model</p>
                            <p className="text-sm font-semibold">
                                {meta.model || "N/A"}
                            </p>
                        </div>

                        <div className="border rounded-lg p-3">
                            <p className="text-xs text-gray-500">Latency</p>
                            <p className="text-lg font-semibold">
                                {meta.latency_ms != null
                                    ? `${meta.latency_ms} ms`
                                    : "N/A"}
                            </p>
                        </div>
                    </div>

                    {/* Input Chunk References */}
                    <div className="mb-5">
                        <h3 className="text-sm font-semibold mb-2">
                            Input Chunks ({inputChunks.length})
                        </h3>

                        {inputChunks.length > 0 ? (
                            <div className="border rounded-lg divide-y">
                                {inputChunks.map((chunk, index) => (
                                    <div
                                        key={chunk.chunk_id ?? index}
                                        className="p-3 text-sm"
                                    >
                                        <p className="font-medium">
                                            {chunk.document_name || "Unknown Document"}
                                        </p>

                                        <p className="text-xs text-gray-500 mt-1">
                                            Chunk Index: {chunk.chunk_index ?? "N/A"}
                                            {" | "}
                                            Chunk ID: {chunk.chunk_id ?? "N/A"}
                                        </p>
                                    </div>
                                ))}
                            </div>
                        ) : (
                            <p className="text-sm text-gray-500">
                                No input chunk metadata available.
                            </p>
                        )}
                    </div>

                    {/* Input and Output Context */}
                    <div className="space-y-5">
                        <div>
                            <h3 className="text-sm font-semibold mb-2">
                                Input Context
                            </h3>
                            {renderText(llmCompression.input_text)}
                        </div>

                        <div>
                            <h3 className="text-sm font-semibold mb-2">
                                Output Context
                            </h3>
                            {renderText(llmCompression.output_text)}
                        </div>
                    </div>
                </>
            )}
        </StageCard>
    );
}

export default LLMCompressionPanel;