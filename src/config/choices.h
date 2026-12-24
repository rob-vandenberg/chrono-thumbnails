// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#pragma once

#include "config/field_values.h"

#include <QJsonObject>

// --- Version ------------------------------------------------------------
// choices.h 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
// The settings that are one choice in the Settings window, where older versions had several on/off fields with a rule between
// them (D-029): what the program reads from each choice, and how the fields of an older file become the choice, by exactly
// the rule those versions followed.
namespace thumbnails {

// The grid grows, or more sheets are made, for frames that do not fit
bool extends(const FieldValues &profile);
bool severalSheets(const FieldValues &profile);
// Beside the parts, the one sheet with every frame
bool mainSheetToo(const FieldValues &profile);
bool barsInBackground(const FieldValues &profile);
bool skipExisting(const FieldValues &program);
bool alwaysNumbered(const FieldValues &program);
bool preventCollisions(const FieldValues &program);

// The choices an older file lacks, from its old fields; one it holds is not among them. Several files for one video was a
// setting of the program then, the same for every profile
QJsonObject profileChoices(const QJsonObject &stored, bool oldSeveralFiles);
QJsonObject programChoices(const QJsonObject &stored);

}  // namespace thumbnails
