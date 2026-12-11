import StageCard from "./StageCard";
import ChunkCard from "./ChunkCard";

function RetrievalPanel({ retrieval }) {
    if(!retrieval) return null;

    const weights = retrieval.meta?.weights || {};
    const chunks = retrieval.chunks || [];

    return (
        <StageCard title="Retrieval">
            {/* Retrieval weights */}
            <div className="mb-5 border rounded-lg p-3">
                <h3 className="text-sm font-semibold mb-3">
                    Hybrid Search Configuration
                </h3>

                <div className="grid grid-cols-2 gap-4">
                    <div>
                        <p className="text-xs text-gray-500">
                            Vector Weight
                        </p>
                        <p className="text-lg font-semibold">
                            {weights?.vector_weight}
                        </p>
                    </div>
                    <div>
                        <p className="text-xs text-gray-500">
                            FTS Weight
                        </p>
                        <p className="text-lg font-semibold">
                            {weights?.fts_weight}
                        </p>
                    </div>
                </div>
            </div>

            {/* Retrieved chunks */}
            <div>
                <div className="flex items-center justify-between mb-3">
                    <h3 className="text-sm font-semibold">
                        Retrieved Chunks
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
                            />
                        ))}
                    </div>
                ) : (
                    <p className="text-sm text-gray-500">
                        No chunks retrieved
                    </p>
                )}
            </div>
        </StageCard>
    )
}

export default RetrievalPanel;