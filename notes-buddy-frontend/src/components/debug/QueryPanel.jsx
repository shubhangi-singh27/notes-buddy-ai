import StageCard from "./StageCard";

function QueryPanel({query}) {
    if (!query) return null;

    return (
        <StageCard title="Query">
            <div className="space-y-4">
                {/* Original Question */}
                <div>
                    <p className="text-sm font-medium text=gray-500 mb-1">
                        Original Question
                    </p>
                    <p className="text-sm">
                        {query.original}
                    </p>
                </div>
                
                {/* Retrieval Query */}
                <div>
                    <p className="text-sm font-medium text-gray-500 mb-1">
                        Retrieval Query
                    </p>
                    <p className="text-sm">
                        {query.retrieval_query}
                    </p>
                </div>

                {/* Answer Query */}
                <div>
                    <p className="text-sm font-medium text-gray-500 mb-1">
                        Retrieval Query
                    </p>
                    <p className="text-sm">
                        {query.answer_query}
                    </p>
                </div>

                {/* Query Rewriting Status */}
                <div className="flex items-center justify-between border-t p-3">
                    <span className="text-sm font-medium">
                        Query Rewriting
                    </span>
                    <span
                        className={`text-xs font-medium px-2 py-1 rounded ${
                            query.rewrite_enabled
                                ? "bg-green-100 text-green-700"
                                : "bg-gray-100 text-gray-600"
                        }`}
                    >
                        {query.rewrite_enabled ? "Enabled" : "Disabled"}
                    </span>
                </div>
            </div>
        </StageCard>
    )
}

export default QueryPanel;