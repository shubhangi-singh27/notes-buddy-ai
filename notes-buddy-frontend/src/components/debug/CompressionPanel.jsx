import StageCard from "./StageCard";
import ChunkCard from "./ChunkCard";

function CompressionPanel({ compression, enabled }) {
    if (!compression) return null;

    const chunks = compression.chunks || [];
    const tokensBefore = compression.tokens_before;
    const tokensAfter = compression.tokens_after;

    const reduction = 
        tokensBefore > 0 && tokensAfter != null
            ? ((tokensBefore - tokensAfter) / tokensBefore) * 100
            : null;


    return (
        <StageCard title="Context Compression">
            {!enabled && (
                <p className="text-sm text-gray-500 mb-4">
                    Compression is disabled.
                </p>
            )}

            {enabled && (
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 mb-5 border rounded-lg p-3">
                    <div>
                        <p className="text-xs text-gray-500">
                            Tokens Before
                        </p>
                        <p className="text-lg font-semibold">
                            {tokensBefore ?? "N/A"}
                        </p>
                    </div>

                    <div>
                        <p className="text-xs text-gray-500">
                            Tokens After
                        </p>
                        <p className="text-lg font-semibold">
                            {tokensAfter ?? "N/A"}
                        </p>
                    </div>

                    <div>
                        <p className="text-xs text-gray-500">
                            Token Reduction
                        </p>
                        <p className="text-lg font-semibold">
                            {reduction != null
                                ? `${reduction.toFixed(2)}%` 
                                : "N/A"}
                        </p>
                    </div>
                </div>
            )}

            {/* Compressed Chunks */}
            <div>
                <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-semibold">
                        Compressed Chunks
                    </h3>

                    <span className="text-xs text-gray-500">
                        {chunks.length} chunks
                    </span>
                </div>

                {chunks.length > 0 ? (
                    <div className="space-y-3">
                        {chunks.map((chunk) => (
                            <ChunkCard
                                key={chunk.chunk_id}
                                chunk={chunk}
                                textField="compressed_text"
                                showOriginalText={true}
                            />
                        ))}
                    </div>
                ) : (
                    <p className="text-sm text-gray-500">
                        No chunks available after compression.
                    </p>
                )}
            </div>
        </StageCard>
    )
}

export default CompressionPanel;