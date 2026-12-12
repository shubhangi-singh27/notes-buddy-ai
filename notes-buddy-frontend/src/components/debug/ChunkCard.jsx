function ChunkCard({chunk, textField = "text", showOriginalText=false}) {
    if (!chunk) return null;
    const scores = chunk.scores || {};
    const meta = chunk.meta || {};

    const chunkText = chunk[textField] || chunk.text || "";

    const scoreLabels = {
        vector_score: "Vector Score",
        fts_score: "FTS Score",
        combined_score: "Combined Score",
        rrf_score: "RRF Score",
        rerank_score: "Rerank Score",
    };

    return (
        <div className="border rounded-lg p-4 space-y-3">

            {/* Document information */}
            <div>
                <h3 className="font-medium text-sm">
                    {chunk.document_name || "Unknown Document"}
                </h3>

                <p className="text-xs text-gray-500 mt-1">
                    Chunk {chunk.chunk_index ?? "N/A"}
                    {" . "}
                    ID: {chunk.chunk_id ?? "N/A"}
                </p>
            </div>

            {/* Ranking information */}
            {(meta.retrieval_index != null ||
                meta.rerank_index != null) && (
                <div className="flex flex-wrap gap-3 text-xs text-gray-500">
                    {meta.retrieval_index != null && (
                        <span>
                            Retrieval Rank: {meta.retrieval_index}
                        </span>
                    )}
                    {meta.rerank_index != null && (
                        <span>
                            Rerank Rank: {meta.rerank_index}
                        </span>
                    )}
                </div>
            )}

            {/* Original text */}
            {showOriginalText && (
                <div>
                    <p className="text-xs font-medium text-gray-500 mb-1">
                        Original Text
                    </p>

                    <div className="text-sm whitespace-pre-wrap break-words max-h-64 overflow-y-auto">
                        {chunk.text || "No original text available"}
                    </div>
                </div>
            )}

            {/* Chunk text */}
            <div>
                <p className="text-xs font-medium text-gray-500 mb-1">
                    {textField === "compressed_text"
                        ? "Compressed Text"
                        : "Chunk Content"}
                </p>

                    <div className="text-sm whitespace-pre-wrap break-words max-h-64 overflow-y-auto">
                        {chunkText || "No text available"}
                    </div>
            </div>
            
            {/* Scores */}
            {Object.keys(scores).length > 0 && (
                <div className="border-t pt-3">
                    <p className="text-xs font-medium text-gray-500 mb-2">
                        Scores
                    </p>

                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                        {Object.entries(scores).map(([key, value]) => (
                            <div key={key}>
                                <p className="text-xs text-gray-500">
                                    {scoreLabels[key] || key}
                                </p>

                                <p className="text-sm font-medium">
                                    {typeof value === "number"
                                        ? value.toFixed(4)
                                        : String(value)}
                                </p>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}

export default ChunkCard;