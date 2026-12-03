#include "Graph.h"

int Graph::VertexCount() const
{
    return vertexCount;
}

bool Graph::AddVertex()
{
    if (vertexCount == MaxVertices)
        return false;

    ++vertexCount;
    return true;
}

void Graph::Clear()
{
    for (int from = 0; from < vertexCount; ++from)
        for (int to = 0; to < vertexCount; ++to)
            capacityMatrix[from][to] = 0;

    vertexCount = 0;
}

bool Graph::SetCapacity(int from, int to, int capacity)
{
    if (!HasVertex(from) || !HasVertex(to) || from == to || capacity < 0)
        return false;

    capacityMatrix[from][to] = capacity;
    return true;
}

int Graph::Capacity(int from, int to) const
{
    if (!HasVertex(from) || !HasVertex(to))
        return 0;

    return capacityMatrix[from][to];
}

bool Graph::HasVertex(int vertex) const
{
    return vertex >= 0 && vertex < vertexCount;
}
