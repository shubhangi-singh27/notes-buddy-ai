import StageCard from "./StageCard";
import ChunkCard from "./ChunkCard";

function RerankPanel({ chunks, enabled }) {
    if(!chunks) return null;

    return (
        <StageCard title="Reranking">
            {!enabled && (
                <p className="text-sm text-gray-500 mb-4">
                    Reranking is disabled. Chunks are shown in their original retrieval order.
                </p>
            )}

            {enabled && chunks.length > 0 && 
                !chunks.some(
                    (chunk) => chunk.scores?.rerank_score !== null
                ) && (
                    <p className="text-sm text-amber-700 mb-4">
                        No reranking score available.
                        The backend may have returned fallback results.
                    </p>
                )
            }

            <div className="space-y-3">
                {chunks.length > 0 ? (
                    chunks.map((chunk) => (
                        <ChunkCard
                            key={chunk.chunk_id}
                            chunk={chunk}
                        />
                    ))
                ) : (
                    <p className="text-sm text-gray-500">
                        No chunks available.
                    </p>
                )}
            </div>
        </StageCard>
    )
}

export default RerankPanel;