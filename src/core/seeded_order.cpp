// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "core/seeded_order.h"

#include <QCryptographicHash>

#include <algorithm>
#include <array>
#include <bit>
#include <utility>

// --- Version ------------------------------------------------------------
// seeded_order.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
namespace thumbnails {

namespace {

class Twister {
public:
    explicit Twister(const std::vector<quint32> &key)
    {
        m_state[0] = 19650218U;
        for (size_t i = 1; i < Size; ++i)
            m_state[i] = 1812433253U * (m_state[i - 1] ^ (m_state[i - 1] >> 30)) + quint32(i);
        size_t i = 1;
        size_t j = 0;
        for (size_t k = std::max(Size, key.size()); k > 0; --k) {
            m_state[i] = (m_state[i] ^ ((m_state[i - 1] ^ (m_state[i - 1] >> 30)) * 1664525U)) + key[j] + quint32(j);
            next(i);
            j = (j + 1) % key.size();
        }
        for (size_t k = Size - 1; k > 0; --k) {
            m_state[i] = (m_state[i] ^ ((m_state[i - 1] ^ (m_state[i - 1] >> 30)) * 1566083941U)) - quint32(i);
            next(i);
        }
        m_state[0] = 0x80000000U;
    }

    // A number below the limit, each as likely as the other
    quint32 below(quint32 limit)
    {
        const int bits = std::bit_width(limit);
        quint32 drawn = draw() >> (32 - bits);
        while (drawn >= limit)
            drawn = draw() >> (32 - bits);
        return drawn;
    }

private:
    static constexpr size_t Size = 624;
    static constexpr size_t Middle = 397;

    void next(size_t &i)
    {
        if (++i >= Size) {
            m_state[0] = m_state[Size - 1];
            i = 1;
        }
    }

    quint32 draw()
    {
        if (m_at == Size) {
            for (size_t k = 0; k < Size; ++k) {
                const quint32 y = (m_state[k] & 0x80000000U) | (m_state[(k + 1) % Size] & 0x7fffffffU);
                m_state[k] = m_state[(k + Middle) % Size] ^ (y >> 1) ^ ((y & 1U) ? 0x9908b0dfU : 0U);
            }
            m_at = 0;
        }
        quint32 y = m_state[m_at++];
        y ^= y >> 11;
        y ^= (y << 7) & 0x9d2c5680U;
        y ^= (y << 15) & 0xefc60000U;
        return y ^ (y >> 18);
    }

    std::array<quint32, Size> m_state{};
    size_t m_at = Size;
};

// The text and its hash as one large number, in words of 32 bits, the lowest first
std::vector<quint32> keyOf(const QString &seed)
{
    const QByteArray text = seed.toUtf8();
    const QByteArray bytes = text + QCryptographicHash::hash(text, QCryptographicHash::Sha512);
    std::vector<quint32> key;
    for (qsizetype end = bytes.size(); end > 0; end -= 4) {
        quint32 word = 0;
        for (qsizetype at = std::max<qsizetype>(0, end - 4); at < end; ++at)
            word = (word << 8) | quint8(bytes[at]);
        key.push_back(word);
    }
    while (key.size() > 1 && key.back() == 0)
        key.pop_back();
    return key;
}

}  // namespace

void shuffleBySeed(std::vector<int> &numbers, const QString &seed)
{
    Twister twister(keyOf(seed));
    for (size_t last = numbers.size(); last > 1; --last)
        std::swap(numbers[last - 1], numbers[twister.below(quint32(last))]);
}

}  // namespace thumbnails
