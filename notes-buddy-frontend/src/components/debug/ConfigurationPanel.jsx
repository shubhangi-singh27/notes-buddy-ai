function ConfigurationPanel({
    config,
    onConfigChange
}) {
    function updateBoolean(key) {
        onConfigChange(prev => ({
            ...prev,
            [key]: !prev[key]
        }));
    }

    function updateValue(key, value) {
        onConfigChange(prev => ({
            ...prev,
            [key]: value
        }));
    }

    return (
        <div className="border rounded-lg p-5 mt-6 space-y-6">
            <h2 className="text-xl font-semibold">
                Configuration
            </h2>
            <div>
                <h3 className="font-medium mb-3">
                    Pipeline
                </h3>
                <div className="space-y-2">
                    <label className="flex items-center gap-2">
                        <input
                        type="checkbox"
                        checked={config.rewrite_query}
                        onChange={() => updateBoolean("rewrite_query")}
                        />
                        Rewrite Query
                    </label>

                    <label className="flex items-center gap-2">
                        <input
                        type="checkbox"
                        checked={config.rerank}
                        onChange={() => updateBoolean("rerank")}
                        />
                        Rerank
                    </label>

                    <label className="flex items-center gap-2">
                        <input
                        type="checkbox"
                        checked={config.compression}
                        onChange={() => updateBoolean("compression")}
                        />
                        Compression
                    </label>

                    <label className="flex items-center gap-2">
                        <input
                        type="checkbox"
                        checked={config.llm_compression}
                        onChange={() => updateBoolean("llm_compression")}
                        />
                        LLM Compression
                    </label>
                </div>
            </div>

            <div>
                <h3 className="font-medium mb-3">
                    Retrieval
                </h3>

                <div className="grid grid-cols-3 gap-4">
                    <div>
                        <label className="block text-sm mb-1">
                            Top K
                        </label>
                        <input
                            type="number"
                            value={config.top_k}
                            onChange={(e) => updateValue("top_k", Number(e.target.value))}
                            className="w-full border rounded p-2"
                        />
                    </div>

                    <div>
                        <label className="block text-sm mb-1">
                            Vector Limit
                        </label>
                        <input
                            type="number"
                            value={config.vector_limit}
                            onChange={(e) => updateValue("vector_limit", Number(e.target.value))}
                            className="w-full border rounded p-2"
                        />
                    </div>

                    <div>
                        <label className="block text-sm mb-1">
                            FTS Limit
                        </label>
                        <input
                            type="number"
                            value={config.fts_limit}
                            onChange={(e) => updateValue("fts_limit", Number(e.target.value))}
                            className="w-full border rounded p-2"
                        />
                    </div>
                </div>
            </div>

            <div>
                <h3 className="font-medium mb-3">
                    Hybrid Search
                </h3>
                <label className="block text-sm mb-2">
                    Retrieval Balance
                </label>

                <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    value={config.vector_weight}
                    onChange={(e) => {
                        const vectorWeight = Number(e.target.value);

                        onConfigChange(prev => ({
                            ...prev,
                            vector_weight: vectorWeight,
                            fts_weight: Number((1 - vectorWeight).toFixed(2)),
                        }));
                    }}
                    className="w-full"
                />
                <div className="flex justify-between text-xs text-gray-500 mt-1">
                    <span>Full Text Search</span>
                    <span>Vector Search</span>
                </div>

                <div className="grid grid-cols-2 gap-4 mt-4">
                    <div className="border rounded p-3 text-center">
                        <div className="text-sm text-gray-500">
                            Vector Weight
                        </div>
                        <div className="text-xl font-semibold">
                            {config.vector_weight.toFixed(2)}
                        </div>
                    </div>
                    <div className="border rounded p-3 text-center">
                        <div className="text-sm text-gray-500">
                            FTS Weight
                        </div>
                        <div className="text-xl font-semibold">
                            {config.fts_weight.toFixed(2)}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

export default ConfigurationPanel;