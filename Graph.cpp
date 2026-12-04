#include "Graph.h"

int Graph::VertexCount() const
{
    return vertexCount;
}

bool Graph::AddVertex()
{
    bool canAdd = vertexCount < MaxVertices;
    if (canAdd)
        ++vertexCount;

    return canAdd;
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
    bool valid = HasVertex(from) && HasVertex(to) && from != to && capacity >= 0;
    if (valid)
        capacityMatrix[from][to] = capacity;

    return valid;
}

int Graph::Capacity(int from, int to) const
{
    return HasVertex(from) && HasVertex(to) ? capacityMatrix[from][to] : 0;
}

bool Graph::HasVertex(int vertex) const
{
    return vertex >= 0 && vertex < vertexCount;
}
