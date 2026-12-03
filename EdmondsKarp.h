#pragma once

#include "Graph.h"

struct FlowStep
{
    int vertices[Graph::MaxVertices] = {};
    int length = 0;
    long long added = 0;
    // canceled[i] относится к переходу vertices[i] → vertices[i + 1].
    long long canceled[Graph::MaxVertices] = {};
};

class EdmondsKarp
{
public:
    bool Start(const Graph& graph, int sourceVertex, int sinkVertex);
    void Reset();
    bool NextStep(FlowStep& step);
    bool IsFinished() const;
    long long TotalFlow() const;
    int EdgeFlow(int from, int to) const;

private:
    bool FindPath(int parent[]) const;

    int vertexCount = 0;
    int source = 0;
    int sink = 0;
    bool finished = true;
    long long totalFlow = 0;
    long long residual[Graph::MaxVertices][Graph::MaxVertices] = {};
    int flow[Graph::MaxVertices][Graph::MaxVertices] = {};
};
