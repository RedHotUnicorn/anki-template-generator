/* Activity data parsing and validation. This module is intentionally UI-independent. */
(function (root) {
  "use strict";

  function splitTable(input, rowSeparator, columnSeparator, maxColumnSplits) {
    var source = String(input == null ? "" : input).replace(/\r\n?/g, "\n").replace(/\n[ \t]*\n+/g, "\n");
    var marker = rowSeparator.slice(rowSeparator.lastIndexOf("\n") + 1);
    var rows = [];
    var row = [];
    var cell = "";
    var index = 0;
    if (marker && source.trimStart().indexOf(marker) === 0) {
      source = source.trimStart().slice(marker.length);
    }
    while (index < source.length) {
      if (source.charAt(index) === "\\") {
        if (source.charAt(index + 1) === "\\") {
          cell += "\\";
          index += 2;
        } else if (source.slice(index + 1, index + 1 + rowSeparator.length) === rowSeparator) {
          cell += rowSeparator;
          index += rowSeparator.length + 1;
        } else if (columnSeparator &&
                   source.slice(index + 1, index + 1 + columnSeparator.length) === columnSeparator) {
          cell += columnSeparator;
          index += columnSeparator.length + 1;
        } else {
          cell += "\\";
          index += 1;
        }
      } else if (source.slice(index, index + rowSeparator.length) === rowSeparator) {
        row.push(cell.trim());
        if (row.some(function (value) { return value !== ""; })) rows.push(row);
        row = [];
        cell = "";
        index += rowSeparator.length;
      } else if (columnSeparator &&
                 (maxColumnSplits === undefined || row.length < maxColumnSplits) &&
                 source.slice(index, index + columnSeparator.length) === columnSeparator) {
        row.push(cell.trim());
        cell = "";
        index += columnSeparator.length;
      } else {
        cell += source.charAt(index);
        index += 1;
      }
    }
    row.push(cell.trim());
    if (row.some(function (value) { return value !== ""; })) rows.push(row);
    return rows;
  }

  function fail(errors, field, row, code, message) {
    errors.push({ field: field, row: row, code: code, message: message });
  }

  function uniqueIdMap(raw, field, options, errors) {
    var result = Object.create(null);
    var rows = splitTable(raw, options.rowSeparator, options.columnSeparator, 2);
    rows.forEach(function (cells, index) {
      var rowNumber = index + 1;
      if ((cells.length !== 2 && cells.length !== 3) || !cells[0] || !cells[1]) {
        fail(errors, field, rowNumber, "DIMENSION_ROW_INVALID",
          "Each dimension row must contain a non-empty ID and short display value.");
        return;
      }
      var id = cells[0];
      var presentation = {
        display: cells[1],
        rich: cells.length === 3 ? cells[2] : ""
      };
      if (Object.prototype.hasOwnProperty.call(result, id)) {
        var existing = result[id];
        if (existing.display !== presentation.display || existing.rich !== presentation.rich) {
          fail(errors, field, rowNumber, "DIMENSION_ID_CONFLICT",
            "The same ID has conflicting display values.");
        }
        return;
      }
      result[id] = presentation;
    });
    return result;
  }

  function parseDistractors(raw, field, options, errors) {
    var rows = splitTable(raw, options.rowSeparator, "", 1);
    var seen = Object.create(null);
    var result = [];
    rows.forEach(function (cells, index) {
      var value = cells[0] || "";
      if (cells.length !== 1 || !value) {
        fail(errors, field, index + 1, "DISTRACTOR_ROW_INVALID",
          "Each distractor row must contain exactly one non-empty value.");
        return;
      }
      if (!Object.prototype.hasOwnProperty.call(seen, value)) {
        seen[value] = true;
        result.push(value);
      }
    });
    return result;
  }

  function parseActivityData(input) {
    var config = input || {};
    var options = {
      rowSeparator: config.rowSeparator || "\n|",
      columnSeparator: config.columnSeparator || "~"
    };
    var errors = [];
    var factsField = config.factsField || "facts";
    var sourceField = config.sourceDimensionField || null;
    var targetField = config.targetDimensionField || null;
    var sourceDistractorsField = config.sourceDistractorsField || null;
    var targetDistractorsField = config.targetDistractorsField || null;

    if (typeof config.facts !== "string" || !config.facts.trim()) {
      fail(errors, factsField, 0, "FACTS_REQUIRED", "The facts field is required and must not be empty.");
    }

    var sourceMap = sourceField
      ? uniqueIdMap(config.sourceDimension, sourceField, options, errors) : null;
    var targetMap = targetField
      ? uniqueIdMap(config.targetDimension, targetField, options, errors) : null;
    var sourceDistractorIds = sourceDistractorsField
      ? parseDistractors(config.sourceDistractors, sourceDistractorsField, options, errors) : [];
    var targetDistractorIds = targetDistractorsField
      ? parseDistractors(config.targetDistractors, targetDistractorsField, options, errors) : [];

    var facts = splitTable(config.facts, options.rowSeparator, options.columnSeparator);
    var relations = [];
    var relationSeen = Object.create(null);
    var sourceObjects = Object.create(null);
    var targetObjects = Object.create(null);

    facts.forEach(function (cells, index) {
      var rowNumber = index + 1;
      if (cells.length !== 2 || !cells[0] || !cells[1]) {
        fail(errors, factsField, rowNumber, "FACT_ROW_INVALID",
          "Each fact row must contain exactly one non-empty Source ID and Target ID.");
        return;
      }
      var sourceId = cells[0];
      var targetId = cells[1];
      if (sourceMap && !Object.prototype.hasOwnProperty.call(sourceMap, sourceId)) {
        fail(errors, sourceField, rowNumber, "SOURCE_ID_UNRESOLVED",
          "Source ID '" + sourceId + "' is missing from its dimension.");
        return;
      }
      if (targetMap && !Object.prototype.hasOwnProperty.call(targetMap, targetId)) {
        fail(errors, targetField, rowNumber, "TARGET_ID_UNRESOLVED",
          "Target ID '" + targetId + "' is missing from its dimension.");
        return;
      }
      var relationKey = JSON.stringify([sourceId, targetId]);
      if (!Object.prototype.hasOwnProperty.call(relationSeen, relationKey)) {
        relationSeen[relationKey] = true;
        relations.push({ sourceId: sourceId, targetId: targetId });
      }
      sourceObjects[sourceId] = sourceMap ? sourceMap[sourceId] : sourceId;
      targetObjects[targetId] = targetMap ? targetMap[targetId] : targetId;
    });

    function resolveDistractors(ids, map, field) {
      return ids.reduce(function (result, id, index) {
        if (map && !Object.prototype.hasOwnProperty.call(map, id)) {
          fail(errors, field, index + 1, "DISTRACTOR_ID_UNRESOLVED",
            "Distractor ID '" + id + "' is missing from its dimension.");
          return result;
        }
        var presentation = map ? map[id] : { display: id, rich: "" };
        var entry = { id: id, display: presentation.display };
        if (presentation.rich) entry.rich = presentation.rich;
        result.push(entry);
        return result;
      }, []);
    }

    var sourceDistractors = resolveDistractors(
      sourceDistractorIds, sourceMap, sourceDistractorsField
    );
    var targetDistractors = resolveDistractors(
      targetDistractorIds, targetMap, targetDistractorsField
    );

    function toObjects(values) {
      return Object.keys(values).map(function (id) {
        var presentation = values[id];
        if (typeof presentation === "string") presentation = { display: presentation };
        var entry = { id: id, display: presentation.display };
        if (presentation.rich) entry.rich = presentation.rich;
        return entry;
      });
    }

    return {
      valid: errors.length === 0,
      errors: errors,
      relations: relations,
      sources: toObjects(sourceObjects),
      targets: toObjects(targetObjects),
      sourceDistractors: sourceDistractors,
      targetDistractors: targetDistractors
    };
  }


  function buildDirectionModel(data, direction) {
    var errors = [];
    if (!data || data.valid !== true || !Array.isArray(data.relations)) {
      return {
        valid: false,
        errors: [{
          code: "ACTIVITY_DATA_INVALID",
          message: "Direction model requires successfully parsed Activity data."
        }]
      };
    }
    if (direction !== "source_to_target" && direction !== "target_to_source") {
      return {
        valid: false,
        errors: [{
          code: "ACTIVITY_DIRECTION_INVALID",
          message: "Direction must be 'source_to_target' or 'target_to_source'."
        }]
      };
    }

    var reverse = direction === "target_to_source";
    var itemSide = reverse ? "target" : "source";
    var groupSide = reverse ? "source" : "target";
    var itemIdKey = reverse ? "targetId" : "sourceId";
    var groupIdKey = reverse ? "sourceId" : "targetId";
    var itemObjects = reverse ? (data.targets || []) : (data.sources || []);
    var groupObjects = reverse ? (data.sources || []) : (data.targets || []);
    var additionalGroups = reverse
      ? (data.sourceDistractors || [])
      : (data.targetDistractors || []);
    var itemLookup = Object.create(null);
    var groupLookup = Object.create(null);
    var itemIds = [];
    var groupIds = [];
    var itemSeen = Object.create(null);
    var groupSeen = Object.create(null);
    var correctGroupsByItem = Object.create(null);

    itemObjects.forEach(function (item) {
      itemLookup["$" + item.id] = item;
    });
    groupObjects.forEach(function (group) {
      groupLookup["$" + group.id] = group;
    });
    data.relations.forEach(function (relation) {
      var itemId = relation[itemIdKey];
      var groupId = relation[groupIdKey];
      var itemKey = "$" + itemId;
      var groupKey = "$" + groupId;
      if (!Object.prototype.hasOwnProperty.call(itemSeen, itemKey)) {
        itemSeen[itemKey] = true;
        itemIds.push(itemId);
        correctGroupsByItem[itemKey] = [];
      }
      if (!Object.prototype.hasOwnProperty.call(groupSeen, groupKey)) {
        groupSeen[groupKey] = true;
        groupIds.push(groupId);
      }
      var linked = correctGroupsByItem[itemKey];
      if (linked.indexOf(groupId) === -1) linked.push(groupId);
    });

    var items = itemIds.map(function (id) {
      var key = "$" + id;
      var presentation = Object.prototype.hasOwnProperty.call(itemLookup, key)
        ? itemLookup[key] : { display: id };
      var item = {
        id: id,
        display: presentation.display,
        correctGroupIds: correctGroupsByItem[key].slice()
      };
      if (presentation.rich) item.rich = presentation.rich;
      return item;
    });
    var groups = groupIds.map(function (id) {
      var key = "$" + id;
      var presentation = Object.prototype.hasOwnProperty.call(groupLookup, key)
        ? groupLookup[key] : { display: id };
      var group = {
        id: id,
        display: presentation.display,
        isDistractor: false
      };
      if (presentation.rich) group.rich = presentation.rich;
      return group;
    });

    additionalGroups.forEach(function (group) {
      var key = "$" + group.id;
      if (Object.prototype.hasOwnProperty.call(groupSeen, key)) return;
      groupSeen[key] = true;
      var distractor = {
        id: group.id,
        display: group.display,
        isDistractor: true
      };
      if (group.rich) distractor.rich = group.rich;
      groups.push(distractor);
    });

    return {
      valid: errors.length === 0,
      errors: errors,
      direction: direction,
      itemSide: itemSide,
      groupSide: groupSide,
      items: items,
      groups: groups
    };
  }


  function shuffleCopy(values, random) {
    var copy = values.slice();
    for (var index = copy.length - 1; index > 0; index -= 1) {
      var target = Math.floor(random() * (index + 1));
      var current = copy[index];
      copy[index] = copy[target];
      copy[target] = current;
    }
    return copy;
  }

  function selectionError(code, message, context) {
    return {
      valid: false,
      errors: [{
        code: code,
        message: message,
        context: context || {}
      }]
    };
  }

  function selectActivity(directionModel, options, random) {
    options = options || {};
    random = typeof random === "function" ? random : Math.random;

    if (!directionModel || directionModel.valid !== true ||
        !Array.isArray(directionModel.items) ||
        !Array.isArray(directionModel.groups)) {
      return selectionError(
        "SELECTION_MODEL_INVALID",
        "Selection requires a valid Direction Model."
      );
    }

    var mode = options.mode || "all";
    if (["all", "random", "balanced"].indexOf(mode) === -1) {
      return selectionError(
        "SELECTION_MODE_INVALID",
        "Selection mode must be 'all', 'random', or 'balanced'.",
        { mode: mode }
      );
    }

    var items = directionModel.items;
    var requestedCount = options.count;
    var count;
    if (mode === "all") {
      if (requestedCount !== undefined && requestedCount !== null) {
        return selectionError(
          "SELECTION_COUNT_UNEXPECTED",
          "Selection mode 'all' does not accept a count."
        );
      }
      count = items.length;
    } else {
      if (typeof requestedCount !== "number" ||
          !Number.isInteger(requestedCount) || requestedCount < 1) {
        return selectionError(
          "SELECTION_COUNT_INVALID",
          "Selection modes 'random' and 'balanced' require a positive integer count."
        );
      }
      if (requestedCount > items.length) {
        return selectionError(
          "SELECTION_COUNT_EXCEEDS_ITEMS",
          "Requested count exceeds the number of available question items.",
          { requested: requestedCount, available: items.length }
        );
      }
      count = requestedCount;
    }

    var minPerGroup = options.min_per_group === undefined
      ? 0 : options.min_per_group;
    if (typeof minPerGroup !== "number" ||
        !Number.isInteger(minPerGroup) || minPerGroup < 0) {
      return selectionError(
        "SELECTION_MIN_PER_GROUP_INVALID",
        "min_per_group must be a non-negative integer."
      );
    }

    var shuffleItems = options.shuffle_items === undefined
      ? false : options.shuffle_items;
    var shuffleGroups = options.shuffle_groups === undefined
      ? false : options.shuffle_groups;
    if (typeof shuffleItems !== "boolean" || typeof shuffleGroups !== "boolean") {
      return selectionError(
        "SELECTION_SHUFFLE_INVALID",
        "shuffle_items and shuffle_groups must be booleans."
      );
    }

    var groupOrder = [];
    var groupSeen = Object.create(null);
    directionModel.groups.forEach(function (group) {
      var key = "$" + group.id;
      if (!Object.prototype.hasOwnProperty.call(groupSeen, key)) {
        groupSeen[key] = true;
        groupOrder.push(group.id);
      }
    });

    var groupItemCounts = Object.create(null);
    groupOrder.forEach(function (id) { groupItemCounts["$" + id] = 0; });
    items.forEach(function (item) {
      (item.correctGroupIds || []).forEach(function (groupId) {
        var key = "$" + groupId;
        if (!Object.prototype.hasOwnProperty.call(groupItemCounts, key)) {
          groupItemCounts[key] = 0;
          groupOrder.push(groupId);
        }
        groupItemCounts[key] += 1;
      });
    });

    var linkedGroupIds = groupOrder.filter(function (id) {
      return groupItemCounts["$" + id] > 0;
    });

    if (minPerGroup > 0) {
      var insufficient = linkedGroupIds.filter(function (id) {
        return groupItemCounts["$" + id] < minPerGroup;
      });
      if (insufficient.length) {
        return selectionError(
          "SELECTION_MIN_PER_GROUP_UNAVAILABLE",
          "At least one linked group has fewer available items than min_per_group.",
          { groups: insufficient, min_per_group: minPerGroup }
        );
      }
    }

    var selectedById = Object.create(null);
    var selectedIds = [];
    var selectedCountByGroup = Object.create(null);
    linkedGroupIds.forEach(function (id) {
      selectedCountByGroup["$" + id] = 0;
    });

    function isSelected(item) {
      return Object.prototype.hasOwnProperty.call(selectedById, "$" + item.id);
    }

    function addItem(item) {
      var itemKey = "$" + item.id;
      if (Object.prototype.hasOwnProperty.call(selectedById, itemKey)) return;
      selectedById[itemKey] = true;
      selectedIds.push(item.id);
      (item.correctGroupIds || []).forEach(function (groupId) {
        var groupKey = "$" + groupId;
        if (!Object.prototype.hasOwnProperty.call(selectedCountByGroup, groupKey)) {
          selectedCountByGroup[groupKey] = 0;
        }
        selectedCountByGroup[groupKey] += 1;
      });
    }

    function snapshotGroupCounts() {
      var snapshot = Object.create(null);
      linkedGroupIds.forEach(function (id) {
        snapshot[id] = selectedCountByGroup["$" + id] || 0;
      });
      return snapshot;
    }

    function groupDeficit(groupId) {
      return minPerGroup - (selectedCountByGroup["$" + groupId] || 0);
    }

    function candidateGain(item) {
      return (item.correctGroupIds || []).reduce(function (gain, groupId) {
        return gain + (groupDeficit(groupId) > 0 ? 1 : 0);
      }, 0);
    }

    function chooseCoverageCandidate() {
      var candidates = items.filter(function (item) {
        return !isSelected(item) && candidateGain(item) > 0;
      });
      if (!candidates.length) return null;
      var bestGain = Math.max.apply(null, candidates.map(candidateGain));
      var best = candidates.filter(function (item) {
        return candidateGain(item) === bestGain;
      });
      return best[Math.floor(random() * best.length)];
    }

    if (minPerGroup > 0 && mode !== "all") {
      while (linkedGroupIds.some(function (id) { return groupDeficit(id) > 0; })) {
        if (selectedIds.length >= count) {
          return selectionError(
            "SELECTION_MIN_PER_GROUP_COUNT",
            "The requested count cannot satisfy min_per_group for every linked group.",
            {
              count: count,
              min_per_group: minPerGroup,
              selected_ids: selectedIds.slice(),
              group_counts: snapshotGroupCounts()
            }
          );
        }
        var coverageCandidate = chooseCoverageCandidate();
        if (!coverageCandidate) {
          return selectionError(
            "SELECTION_MIN_PER_GROUP_UNSATISFIED",
            "Could not satisfy min_per_group with the available relationships.",
            { min_per_group: minPerGroup, group_counts: snapshotGroupCounts() }
          );
        }
        addItem(coverageCandidate);
      }
    }

    if (mode === "all") {
      items.forEach(addItem);
    } else if (mode === "random") {
      var remainingRandom = items.filter(function (item) { return !isSelected(item); });
      shuffleCopy(remainingRandom, random)
        .slice(0, count - selectedIds.length)
        .forEach(addItem);
    } else if (mode === "balanced") {
      while (selectedIds.length < count) {
        var available = items.filter(function (item) { return !isSelected(item); });
        if (!available.length) break;

        var eligibleGroups = linkedGroupIds.filter(function (groupId) {
          return available.some(function (item) {
            return (item.correctGroupIds || []).indexOf(groupId) !== -1;
          });
        });
        if (!eligibleGroups.length) {
          shuffleCopy(available, random)
            .slice(0, count - selectedIds.length)
            .forEach(addItem);
          break;
        }

        var lowestCount = Math.min.apply(null, eligibleGroups.map(function (groupId) {
          return selectedCountByGroup["$" + groupId] || 0;
        }));
        var leastRepresented = eligibleGroups.filter(function (groupId) {
          return (selectedCountByGroup["$" + groupId] || 0) === lowestCount;
        });
        var chosenGroup = leastRepresented[Math.floor(random() * leastRepresented.length)];
        var candidatesForGroup = available.filter(function (item) {
          return (item.correctGroupIds || []).indexOf(chosenGroup) !== -1;
        });
        var lowestCandidateLoad = Math.min.apply(null, candidatesForGroup.map(function (item) {
          return (item.correctGroupIds || []).reduce(function (total, groupId) {
            return total + (selectedCountByGroup["$" + groupId] || 0);
          }, 0);
        }));
        var leastLoaded = candidatesForGroup.filter(function (item) {
          return (item.correctGroupIds || []).reduce(function (total, groupId) {
            return total + (selectedCountByGroup["$" + groupId] || 0);
          }, 0) === lowestCandidateLoad;
        });
        addItem(leastLoaded[Math.floor(random() * leastLoaded.length)]);
      }
    }

    var selectedItems = items.filter(isSelected);
    var representedGroupIds = Object.create(null);
    selectedItems.forEach(function (item) {
      (item.correctGroupIds || []).forEach(function (groupId) {
        representedGroupIds["$" + groupId] = true;
      });
    });
    var selectedGroups = directionModel.groups.filter(function (group) {
      return group.isDistractor === true ||
        Object.prototype.hasOwnProperty.call(representedGroupIds, "$" + group.id);
    });

    if (shuffleItems) selectedItems = shuffleCopy(selectedItems, random);
    if (shuffleGroups) selectedGroups = shuffleCopy(selectedGroups, random);

    var groupCounts = snapshotGroupCounts();

    return {
      valid: true,
      errors: [],
      mode: mode,
      direction: directionModel.direction,
      itemSide: directionModel.itemSide,
      groupSide: directionModel.groupSide,
      count: selectedItems.length,
      items: selectedItems,
      groups: selectedGroups,
      selectedIds: selectedItems.map(function (item) { return item.id; }),
      groupCounts: groupCounts
    };
  }

  root.AnkiTemplateActivity = root.AnkiTemplateActivity || {};
  root.AnkiTemplateActivity.parse = parseActivityData;
  root.AnkiTemplateActivity.buildDirectionModel = buildDirectionModel;
  root.AnkiTemplateActivity.select = selectActivity;
  root.AnkiTemplateActivity.splitTable = splitTable;
}(typeof window !== "undefined" ? window : globalThis));
